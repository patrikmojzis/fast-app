# app/models/model.py
import builtins
from collections.abc import Awaitable, Callable
from copy import deepcopy
from datetime import datetime
from types import UnionType
from typing import Annotated, Optional, TypeVar, ClassVar, Any, get_type_hints, get_origin, get_args, Self, Dict, Union
from typing import TYPE_CHECKING

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClientSession
from pymongo import ReturnDocument
from pymongo.errors import BulkWriteError
from pymongo.results import UpdateResult

from fast_app.contracts.policy import Policy  # noqa: F401 - used for resolving forward refs in get_type_hints
from fast_app.core.indexes import Index
from fast_app.core.model_batch_cache import ModelBatchCache
from fast_app.database.mongo import get_db
from fast_app.decorators.db_cache_decorator import cached_db_retrieval
from fast_app.exceptions.common_exceptions import DatabaseNotInitializedException
from fast_app.exceptions.model_exceptions import ModelNotFoundException, RetryTransaction
from fast_app.utils.datetime_utils import now
from fast_app.utils.model_utils import build_search_query_from_string
from fast_app.utils.query_builder import QueryBuilder
from fast_app.utils.serialisation import pascal_case_to_snake_case, serialise
from fast_app.utils.versioned_cache import bump_collection_version_async

if TYPE_CHECKING:
    from motor.motor_asyncio import AsyncIOMotorCollection, AsyncIOMotorCommandCursor
    from fast_app import Observer

from fast_app.contracts.factory import Factory

T = TypeVar('T', bound='Model')
TRelated = TypeVar('TRelated', bound='Model')
# Model.dict shadows the builtin when Python evaluates annotations lazily.
UpdateValues = dict[str, Any]
UpdateExpressions = Callable[[UpdateValues], UpdateValues]
TransactionalFields = Callable[
    [dict[str, Any], AsyncIOMotorClientSession], Awaitable[dict[str, Any]]
]


class Model:
    protected: ClassVar[frozenset[str]] = frozenset({"_id", "created_at", "updated_at"})

    _transactional_fields: ClassVar[TransactionalFields | None] = None
    policy: ClassVar[Optional['Policy']] = None
    _cached_model_fields: ClassVar[Optional[Dict[str, Any]]] = None
    _cached_fillable_fields: ClassVar[Optional[list[str]]] = None
    _cached_all_fields: ClassVar[Optional[list[str]]] = None
    _cached_text_searchable_fields: ClassVar[Optional[list[str]]] = None
    factory: ClassVar[Optional[Factory[T]]] = None

    search_relations: ClassVar[Optional[list[Dict[str, str]]]] = None  # Example: [{"field": "user_id", "model": "User", "search_fields": ["name"]}]
    search_fields: ClassVar[Optional[list[str]]] = None
    indexes: ClassVar[list[Index]] = []
    compare_normalizers: ClassVar[Dict[str, Any]] = {}
    immutable_fields: ClassVar[frozenset[str]] = frozenset()

    _id: Optional[ObjectId] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __init_subclass__(
        cls, *, transactional_fields: TransactionalFields | None = None, **kwargs: Any
    ) -> None:
        if transactional_fields is not None:
            cls._transactional_fields = staticmethod(transactional_fields)
        # A parent may already have cached its own field lists.
        cls._cached_model_fields = None
        cls._cached_fillable_fields = None
        cls._cached_all_fields = None
        cls._cached_text_searchable_fields = None
        for field in cls.immutable_fields:
            if "." in field or field == "updated_at":
                raise ValueError(f"Invalid immutable field: {field}")
        super().__init_subclass__(**kwargs)

    def __init__(self, *args, **kwargs):
        self.observers: list['Observer'] = [] 
        self.clean: dict[str, Any] = {}

        is_from_db = '_id' in kwargs and kwargs['_id'] is not None

        for key, value in kwargs.items():
            if key in self.model_fields().keys():
                if is_from_db:
                    super().__setattr__(key, value)
                else:
                    setattr(self, key, value)

    def __str__(self):
        return str(self.dict())

    @classmethod
    def collection_name(cls) -> str:
        return pascal_case_to_snake_case(cls)

    @classmethod
    async def collection_cls(cls) -> 'AsyncIOMotorCollection':
        db = await get_db()
        if db is None:
            raise DatabaseNotInitializedException()
        return db[cls.collection_name()]

    async def collection(self) -> 'AsyncIOMotorCollection':
        db = await get_db()
        if db is None:
            raise DatabaseNotInitializedException()
        return db[self.collection_name()]

    @classmethod
    @cached_db_retrieval()
    async def exec_find(cls, *args, **kwargs) -> list[builtins.dict]:
        cursor = (await cls.collection_cls()).find(*args, **kwargs)
        return [d async for d in cursor]

    @classmethod
    @cached_db_retrieval()
    async def exec_find_one(cls, *args, **kwargs) -> Optional[builtins.dict[str, Any]]:
        return await (await cls.collection_cls()).find_one(*args, **kwargs)

    @classmethod
    @cached_db_retrieval()
    async def exec_count(cls, *args, **kwargs) -> int:
        return await (await cls.collection_cls()).count_documents(*args, **kwargs)

    async def save(
        self, *, update_expressions: Optional[UpdateExpressions] = None
    ) -> Self:
        if update_expressions is not None:
            # The request cache can hold this instance, including unsaved edits.
            ModelBatchCache.clear(type(self))
            if not self._id:
                raise ValueError("Update expressions require a persisted model")
            await self._update(update_expressions=update_expressions)
        elif self._id:
            await self._update()
        else:
            await self._create()
        return self

    @classmethod
    def model_fields(cls) -> builtins.dict[str, Any]:
        if cls._cached_model_fields is not None:
            return cls._cached_model_fields

        annotations: dict[str, Any] = {}
        for base in cls.__mro__:
            if hasattr(base, '__annotations__'):
                base_hints = get_type_hints(base)
                for name, hint in base_hints.items():
                    # Skip ClassVar annotations and internal control fields
                    if get_origin(hint) is ClassVar:
                        continue
                    # The MRO visits the most specific declaration first.
                    annotations.setdefault(name, hint)

        cls._cached_model_fields = annotations
        return annotations

    @classmethod
    def fillable_fields(cls) -> list[str]:
        if cls._cached_fillable_fields is not None:
            return cls._cached_fillable_fields
        cls._cached_fillable_fields = [f for f in cls.model_fields().keys() if f not in cls.protected]
        return cls._cached_fillable_fields

    @classmethod
    def all_fields(cls) -> list[str]:
        if cls._cached_all_fields is not None:
            return cls._cached_all_fields
        cls._cached_all_fields = [key for key in cls.model_fields().keys()]
        return cls._cached_all_fields

    @classmethod
    def searchable_fields(cls, mode: str = "text") -> list[str]:
        if cls.search_fields:
            return cls.search_fields
        if mode == "text":
            return cls._default_text_searchable_fields()
        return cls.all_fields()

    @staticmethod
    def _is_text_searchable_hint(hint: Any) -> bool:
        if hint is str:
            return True

        origin = get_origin(hint)
        if origin is Annotated:
            annotated_args = get_args(hint)
            return bool(annotated_args) and Model._is_text_searchable_hint(annotated_args[0])
        if origin in (Union, UnionType):
            return any(
                Model._is_text_searchable_hint(arg)
                for arg in get_args(hint)
                if arg is not type(None)
            )

        return False

    @classmethod
    def _default_text_searchable_fields(cls) -> list[str]:
        if cls._cached_text_searchable_fields is not None:
            return cls._cached_text_searchable_fields

        cls._cached_text_searchable_fields = [
            field_name
            for field_name, hint in cls.model_fields().items()
            if cls._is_text_searchable_hint(hint)
        ]
        return cls._cached_text_searchable_fields

    async def _notify_observer(self, hook: str) -> None:
        for observer in self.observers:
            await getattr(observer, hook)(self)

    @staticmethod
    def _build_update_payload(
        set_values: Optional[builtins.dict[str, Any]] = None,
        extra_ops: Optional[builtins.dict[str, Any]] = None,
        touch_timestamp: bool = True,
    ) -> builtins.dict[str, Any]:
        payload: dict[str, Any] = {}
        if extra_ops:
            payload.update({k: v for k, v in extra_ops.items() if k != "$set"})
        if set_values:
            if "$set" in payload and isinstance(payload["$set"], dict):
                payload["$set"].update(set_values)
            else:
                payload["$set"] = dict(set_values)
        if touch_timestamp:
            current_date = payload.get("$currentDate")
            payload["$currentDate"] = dict(current_date) if isinstance(current_date, dict) else {}
            payload["$currentDate"]["updated_at"] = True
        return payload

    @classmethod
    def _check_expression_fields(cls, values: UpdateValues) -> None:
        allowed = set(cls.fillable_fields()) - Model.protected
        invalid = values.keys() - allowed
        if invalid:
            raise ValueError(f"Non-fillable fields in update: {sorted(invalid)}")

    async def _update(
        self, *, update_expressions: Optional[UpdateExpressions] = None
    ) -> None:
        dirty_fields = self.dirty_fields()
        if not dirty_fields:
            self.clean = {}
            return

        await self._notify_observer('on_updating')
        dirty_fields = self.dirty_fields()
        if not dirty_fields:
            self.clean = {}
            return

        if type(self).immutable_fields:
            self._check_update_paths(dirty_fields)

        coll = await self.collection()
        query = await self.query_modifier({'_id': self._id}, "update", self.collection_name())
        set_values = {key: self.get(key) for key in dirty_fields}
        if update_expressions is None:
            update_payload = self._build_update_payload(
                set_values=set_values,
                extra_ops=None,
                touch_timestamp=True,
            )
            result = await coll.update_one(query, update_payload)
            await self._refresh_after_update(result)
        else:
            # Observers may have changed the set of fields since update().
            self._check_expression_fields(set_values)
            expressions = update_expressions(deepcopy(set_values))
            invalid = expressions.keys() - dirty_fields
            if invalid:
                raise ValueError(
                    f"Update expressions require dirty, unprotected fields: {sorted(invalid)}"
                )

            # A separate refresh could read a later writer's changes before on_updated.
            values = {key: {"$literal": value} for key, value in set_values.items()}
            try:
                data = await coll.find_one_and_update(
                    query,
                    [{"$set": {**values, **expressions, "updated_at": "$$NOW"}}],
                    return_document=ReturnDocument.AFTER,
                )
                if data is None:
                    raise ModelNotFoundException(type(self).__name__)
                for key in self.model_fields():
                    if key in data:
                        super().__setattr__(key, data[key])
                    else:
                        # $$REMOVE restores the field's default on the model.
                        self.__dict__.pop(key, None)
                self.clean = {}
                await bump_collection_version_async(self.collection_name())
            finally:
                # Responses can arrive out of order. An older result must not be primed.
                ModelBatchCache.clear(type(self))

        await self._notify_observer('on_updated')

    async def _create(self) -> None:
        await self._notify_observer('on_creating')
        to_insert = {
            **{key: self.get(key) for key in self.fillable_fields()},
            'created_at': self.get('created_at') or now(),
            'updated_at': self.get('updated_at') or now(),
        }
        data = await self.query_modifier(to_insert, "create", self.collection_name())
        coll = await self.collection()
        if type(self)._transactional_fields is None:
            result = await coll.insert_one(data)
            self._id = result.inserted_id
            await self.refresh()
        else:
            (saved,) = await self._insert_transactionally(coll, [data])
            # A refresh could read a later write before on_created runs.
            for key in self.model_fields():
                if key in saved:
                    super().__setattr__(key, saved[key])
            self.clean = {}
        await bump_collection_version_async(self.collection_name())
        ModelBatchCache.clear(self.__class__)
        if type(self)._transactional_fields is None:
            ModelBatchCache.prime(self.__class__, self._id, self)
        await self._notify_observer('on_created')

    @classmethod
    async def create(cls: type[T], data: builtins.dict[str, Any]) -> T:
        instance = cls(**data)
        await instance.save()
        return instance

    @classmethod
    async def all(cls: type[T]) -> list[T]:
        return await cls.find({})

    async def refresh(self) -> Self:
        coll = await self.collection()
        data = await coll.find_one({'_id': self._id})
        if data:
            model_fields = self.model_fields()
            for key, value in data.items():
                if key in model_fields:
                    super().__setattr__(key, value)
            self.clean = {}
        ModelBatchCache.clear(self.__class__)
        ModelBatchCache.prime(self.__class__, self._id, self)
        return self

    @classmethod
    async def search(
        cls: type[T],
        query: str | builtins.dict[str, Any] | ObjectId | int,
        limit: int = 10,
        skip: int = 0,
        sort: Optional[list[tuple[str, int]]] = None,
        base_filter: Optional[builtins.dict[str, Any]] = None,
    ) -> builtins.dict[str, Any]:
        """
        Search for records in the current collection and related collections.
        """
        if isinstance(query, int):
            query = str(query)

        if isinstance(query, str):
            search_fields = cls.searchable_fields()
        else:
            search_fields = cls.searchable_fields(mode="all")

        if isinstance(query, ObjectId):
            query = {"$or": [{key: query} for key in search_fields]}
            
        current_collection = cls.collection_name()
        
        # Start with direct matches in the current collection
        pipeline = []
        
        # Query for current collection
        base_query = await cls.query_modifier({}, "search", current_collection)
        context_query = base_query
        if base_filter:
            context_query = {"$and": [context_query, base_filter]} if context_query else base_filter

        search_query = build_search_query_from_string(query, search_fields) if isinstance(query, str) else query
        direct_match_query = search_query
        if context_query:
            direct_match_query = {"$and": [context_query, search_query]} if search_query else context_query
        
        # Find direct matches first
        direct_match = {"$match": direct_match_query}
        pipeline.append(direct_match)
        
        # Use relations search only if searching text
        if isinstance(query, str):
            # Add unionWith for each relation to combine results with related lookups
            for relation in cls.search_relations or []:
                related_model_name = pascal_case_to_snake_case(relation["model"])
                foreign_key = relation["field"]
                relation_fields = [field for field in relation.get("search_fields", []) if field]
                if not relation_fields:
                    continue
                                
                # Add unionWith to include related matches
                pipeline.append({
                    "$unionWith": {
                        "coll": related_model_name,
                        "pipeline": [
                            # Find documents in the related collection matching the search query
                            {"$match": {
                                "$and": [
                                    await cls.query_modifier({}, "search", related_model_name),
                                    build_search_query_from_string(query, relation_fields)
                                ]
                            }},
                            # Look up records in the current collection that reference these matches
                            {"$lookup": {
                                "from": current_collection,
                                "localField": "_id",
                                "foreignField": foreign_key,
                                "as": "matches"
                            }},
                            # Unwind to get individual records
                            {"$unwind": {"path": "$matches"}},
                            # Keep only the matching records from the current collection
                            {"$replaceRoot": {"newRoot": "$matches"}},
                            # Apply query context (including optional list filters)
                            {"$match": context_query}
                        ]
                    }
                })
        
        # After collecting all matches, remove duplicates before pagination
        # Use $group with _id to keep only unique documents
        pipeline.append({
            "$group": {
                "_id": "$_id",
                "doc": {"$first": "$$ROOT"}
            }
        })
        
        # Replace root with the deduplicated document
        pipeline.append({
            "$replaceRoot": {"newRoot": "$doc"}
        })
        
        # Apply sort if provided, or default to _id for deterministic ordering
        user_sort = None
        if sort:
            user_sort = {"$sort": {field: direction for field, direction in sort}}
            pipeline.append(user_sort)
        else:
            # Sort by _id for deterministic paging
            pipeline.append({"$sort": {"_id": 1}})
        
        # Add facet stage to get both data and count in one operation
        pipeline.append({
            "$facet": {
                "data": [
                    {"$skip": skip},
                    {"$limit": limit}
                ],
                "count": [
                    {"$count": "total"}
                ]
            }
        })
        
        # Execute aggregation and extract results
        results = await cls.aggregate(pipeline)
        
        data_list = results[0]["data"] if results and results[0] else []
        count_list = results[0]["count"] if results and results[0] else []
        total = count_list[0]["total"] if count_list else 0
        
        # Convert results to model instances
        data = [cls(**item) for item in data_list]
        
        return {
            "meta": {
                "total": total,
                "displaying": len(data),
                "skip": skip,
                "current_page": skip // limit + 1,
                "per_page": limit,
                "last_page": (total + limit - 1) // limit
            },
            "data": data
        }

    @classmethod
    async def find_by_id(cls: type[T], _id: str | ObjectId) -> Optional[T]:
        object_id = ObjectId(_id) if isinstance(_id, str) else _id
        return await ModelBatchCache.load(cls, object_id)

    @classmethod
    async def find(cls: type[T], query: builtins.dict[str, Any], **kwargs) -> list[T]:
        final_query = await cls.query_modifier(query, "find", cls.collection_name())
        results = await cls.exec_find(final_query, **kwargs)
        return [cls(**data) for data in results]

    @classmethod
    async def find_one(
        cls: type[T], query: builtins.dict[str, Any], **kwargs
    ) -> Optional[T]:
        final_query = await cls.query_modifier(query, "find_one", cls.collection_name())
        data = await cls.exec_find_one(final_query, **kwargs)
        return cls(**data) if data else None

    @classmethod
    async def find_or_fail(cls: type[T], query: builtins.dict[str, Any], **kwargs) -> T:
        instance = await cls.find_one(query, **kwargs)
        if not instance:
            raise ModelNotFoundException(cls.__name__)
        return instance

    @classmethod
    async def find_by_id_or_fail(cls: type[T], _id: str | ObjectId) -> T:
        object_id = ObjectId(_id) if isinstance(_id, str) else _id
        instance = await ModelBatchCache.load(cls, object_id)
        if not instance:
            raise ModelNotFoundException(cls.__name__)
        return instance

    @classmethod
    async def exists(cls, query: builtins.dict[str, Any]) -> bool:
        final_query = await cls.query_modifier(query, "count", cls.collection_name())
        return await cls.exec_count(final_query, limit=1) > 0

    @classmethod
    async def first(cls: type[T], **kwargs) -> Optional[T]:
        return await cls.find_one({}, **kwargs)

    @classmethod
    async def first_or_create(
        cls: type[T],
        query: builtins.dict[str, Any],
        data: Optional[builtins.dict[str, Any]] = None,
    ) -> T:
        if data is None:
            data = {}
            
        instance = await cls.find_one(query)
        if instance:
            return instance
        return await cls.create({**query, **data})

    @classmethod
    async def delete_many(cls, query: builtins.dict[str, Any], **kwargs) -> None:
        coll = await cls.collection_cls()
        final_query = await cls.query_modifier(query, "delete_many", cls.collection_name())
        await coll.delete_many(final_query, **kwargs)
        await bump_collection_version_async(cls.collection_name())
        ModelBatchCache.clear(cls)

    async def delete(self) -> None:
        await self._notify_observer('on_deleting')
        coll = await self.collection()
        query = await self.query_modifier({'_id': self._id}, "delete", self.collection_name())
        result = await coll.delete_one(query)
        deleted = result.acknowledged and result.deleted_count > 0
        if deleted or not result.acknowledged:
            await bump_collection_version_async(self.collection_name())
        ModelBatchCache.clear(self.__class__)
        if deleted:
            await self._notify_observer('on_deleted')

    @classmethod
    def _check_update_paths(cls, paths: builtins.set[str]) -> None:
        for path in paths:
            field = path.partition(".")[0]
            if field in cls.immutable_fields:
                raise ValueError(f"Cannot change immutable field: {field}")

    def _check_immutable_field(self, key: str, value: Any) -> None:
        field = key.partition(".")[0]
        if field in type(self).immutable_fields and (key != field or self.get(key) != value):
            raise ValueError(f"Cannot change immutable field: {field}")

    @classmethod
    async def update_many(
        cls, query: builtins.dict[str, Any], data: builtins.dict[str, Any], **kwargs
    ) -> None:
        if cls.immutable_fields:
            paths: set[str] = set()
            for operator, changes in data.items():
                if operator != "$setOnInsert":
                    paths.update(changes)
            paths.update(data.get("$rename", {}).values())
            cls._check_update_paths(paths)
        coll = await cls.collection_cls()
        final_query = await cls.query_modifier(query, "update_many", cls.collection_name())
        if cls._transactional_fields is not None and kwargs.get("upsert"):
            raise ValueError("Upsert would bypass transactional fields")
        update_data = cls._build_update_payload(set_values=data.get("$set"), extra_ops={k: v for k, v in data.items() if k != "$set"}, touch_timestamp=True)
        await coll.update_many(final_query, update_data, **kwargs)
        await bump_collection_version_async(cls.collection_name())
        ModelBatchCache.clear(cls)

    async def update(
        self, data: UpdateValues, *, update_expressions: Optional[UpdateExpressions] = None
    ) -> Self:
        """Save values, optionally computing selected dirty fields atomically in MongoDB.

        The callback receives final dirty values after on_updating observers. It
        returns MongoDB expressions for a subset of those fields. Other values
        are written literally. No-op updates do not evaluate the callback.
        """
        if update_expressions is not None:
            self._check_expression_fields(data)
        if type(self).immutable_fields and self._id is not None:
            # Validate the whole patch before mutating a possibly cached instance.
            for key, value in data.items():
                self._check_immutable_field(key, value)
        for key, value in data.items():
            self.set(key, value)
        if update_expressions is None:
            await self.save()
        else:
            await self.save(update_expressions=update_expressions)
        return self

    async def touch(self) -> Self:
        coll = await self.collection()
        query = await self.query_modifier({'_id': self._id}, "touch", self.collection_name())
        result = await coll.update_one(query, {"$currentDate": {"updated_at": True}})
        await self._refresh_after_update(result)
        return self

    async def _refresh_after_update(self, result: UpdateResult) -> None:
        if result.matched_count == 0:
            ModelBatchCache.clear(type(self))
            raise ModelNotFoundException(type(self).__name__)

        await self.refresh()
        await bump_collection_version_async(self.collection_name())
        ModelBatchCache.clear(self.__class__)
        ModelBatchCache.prime(self.__class__, self._id, self)

    @classmethod
    async def count(cls, query: builtins.dict[str, Any] | None = None, **kwargs) -> int:
        if query is None:
            query = {}
        final_query = await cls.query_modifier(query, "count", cls.collection_name())
        return await cls.exec_count(final_query, **kwargs)

    @classmethod
    async def aggregate(
        cls, pipeline: list[builtins.dict[str, Any]], **kwargs
    ) -> list[builtins.dict[str, Any]]:
        cursor: AsyncIOMotorCommandCursor = (await cls.collection_cls()).aggregate(pipeline, **kwargs)
        return await cursor.to_list(length=None)

    @classmethod
    async def _insert_transactionally(
        cls, coll: 'AsyncIOMotorCollection', data: list[UpdateValues], *, many: bool = False
    ) -> list[UpdateValues]:
        prepare = cls._transactional_fields
        assert prepare is not None

        async def insert(session: AsyncIOMotorClientSession) -> list[UpdateValues]:
            # The driver can replay the callback, including after assigning IDs.
            documents = deepcopy(data)
            for document in documents:
                document.update(await prepare(document, session))
            if many:
                await coll.insert_many(documents, session=session)
                return documents

            result = await coll.insert_one(documents[0], session=session)
            stored = await coll.find_one({"_id": result.inserted_id}, session=session)
            if stored is None:
                raise ModelNotFoundException(cls.__name__)
            return [stored]

        async with await coll.database.client.start_session() as session:
            try:
                saved: list[UpdateValues] = await session.with_transaction(insert)
            except RetryTransaction:
                saved = await session.with_transaction(insert)
        return saved

    @classmethod
    async def insert_many(cls, data: list[builtins.dict[str, Any]]) -> None:
        base_meta = await cls.query_modifier({'created_at': now(), 'updated_at': now()}, "insert_many", cls.collection_name())
        if cls._transactional_fields is None:
            for d in data:
                d.update(base_meta)
            try:
                await (await cls.collection_cls()).insert_many(data)
            except BulkWriteError as exc:
                # Earlier documents in an ordered batch may already be visible.
                if (exc.details or {}).get("nInserted"):
                    try:
                        await bump_collection_version_async(cls.collection_name())
                    except Exception as cache_error:
                        raise exc from cache_error
                    finally:
                        ModelBatchCache.clear(cls)
                raise
        else:
            documents = [{**row, **base_meta} for row in data]
            saved = await cls._insert_transactionally(await cls.collection_cls(), documents, many=True)
            # Factory.seed builds its models from the caller's documents.
            for row, document in zip(data, saved, strict=True):
                row.update(document)
        await bump_collection_version_async(cls.collection_name())
        ModelBatchCache.clear(cls)

    @classmethod
    async def update_or_create(
        cls: type[T], query: builtins.dict[str, Any], data: builtins.dict[str, Any]
    ) -> T:
        instance = await cls.find_one(query)
        if instance:
            await instance.update(data)
        else:
            instance = await cls.create({**query, **data})
        return instance

    @staticmethod
    def _snapshot_value(value: Any) -> Any:
        try:
            return deepcopy(value)
        except Exception:
            return value

    def _remember_original_value(self, key: str) -> None:
        if not self.is_touched(key):
            self.clean[key] = self._snapshot_value(self.get(key))

    def is_touched(self, key: str) -> bool:
        return key in self.clean

    def normalize_for_compare(self, key: str, value: Any) -> Any:
        normalizer = self.compare_normalizers.get(key)
        return normalizer(value) if normalizer else value

    def is_dirty(self, key: str) -> bool:
        if not self.is_touched(key):
            return False

        original_value = self.normalize_for_compare(key, self.clean[key])
        current_value = self.normalize_for_compare(key, self.get(key))
        return current_value != original_value

    def is_pure(self, key: str) -> bool:
        return not self.is_dirty(key)

    def dirty_fields(self) -> builtins.set[str]:
        return {key for key in self.clean.keys() if self.is_dirty(key)}

    def get(self, key: str, default: Any = None) -> Any:
        attr = getattr(self, key, default)
        return attr if attr is not None else default

    def set(self, key: str, value: Any) -> None:
        immutable = type(self).immutable_fields
        if not immutable or key.partition(".")[0] not in immutable:
            self._remember_original_value(key)
        setattr(self, key, value)

    @property
    def id(self) -> Optional[ObjectId]:
        return self._id

    def __setattr__(self, key: str, value: Any) -> None:
        """Override the default setattr to track changes to the model."""
        if type(self).immutable_fields and self._id is not None:
            self._check_immutable_field(key, value)
            if key in type(self).immutable_fields:
                # Equal assignments must not start tracking a mutable value.
                return
        if key in self.model_fields().keys():
            self._remember_original_value(key)

        super().__setattr__(key, value)

    def dict(self, *args, **kwargs):
        """Override the default dict method."""
        data = {key: serialise(getattr(self, key)) for key in self.all_fields()}
        return data

    @classmethod
    async def query_modifier(
        cls, query: builtins.dict, function_name: str = None, model_name: str = None
    ) -> builtins.dict:
        return query
    
    @classmethod
    def scope(cls: type[T], query: Optional[Dict[str, Any]] = None) -> QueryBuilder[T]:
        """Initialize a query builder with optional starting query"""
        return QueryBuilder(cls, query or {})

    #
    # Observers
    #
    def register_observer(self, observer: 'Observer'):
        """Register an observer for this model."""
        self.observers.append(observer)

    #
    # Relationships
    #
    def _get_object_id(self, key: str) -> ObjectId:
        val = getattr(self, key)
        return val if isinstance(val, ObjectId) else ObjectId(val)

    @staticmethod
    def _default_relation_child_key(model_cls: type['Model']) -> str:
        return f"{pascal_case_to_snake_case(model_cls)}_id"

    async def belongs_to(
        self,
        parent_model: type[TRelated],
        parent_key: Optional[str] = None,
        child_key: Optional[str] = None,
        is_object_id: bool = True,
    ) -> Optional[TRelated]:
        parent_key = parent_key or '_id'
        child_key = child_key or self._default_relation_child_key(parent_model)
        if getattr(self, child_key, None) is None:
            return None

        value = self._get_object_id(child_key) if is_object_id else getattr(self, child_key)
        return await ModelBatchCache.load(parent_model, value, key_field=parent_key)

    async def has_one(
        self,
        child_model: type[TRelated],
        parent_key: Optional[str] = None,
        child_key: Optional[str] = None,
    ) -> Optional[TRelated]:
        parent_key = parent_key or '_id'
        child_key = child_key or self._default_relation_child_key(self.__class__)
        if getattr(self, parent_key, None) is None:
            return None

        return await ModelBatchCache.load(child_model, self._get_object_id(parent_key), key_field=child_key)

    async def has_many(
        self,
        child_model: type[TRelated],
        parent_key: Optional[str] = None,
        child_key: Optional[str] = None,
    ) -> list[TRelated]:
        child_model = child_model
        parent_key = parent_key or '_id'
        child_key = child_key or self._default_relation_child_key(self.__class__)
        if getattr(self, parent_key, None) is None:
            return []

        return await child_model.find({child_key: self._get_object_id(parent_key)}, sort=[("_id", -1)])
