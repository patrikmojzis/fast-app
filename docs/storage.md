## storage

Facade over pluggable drivers with named disks and sensible defaults.

Defaults:
- `local`: `<cwd>/storage/local`
- `public`: `<cwd>/storage/public`

### Configure

FastApp registers the local `disk` driver at boot. For S3, install the optional SDK with `pip install boto3` and register `Boto3Driver` before using the disk.

```python
import fast_app.boot
import os

from fast_app.core.storage import Storage
from fast_app.integrations.storage_drivers.boto3_driver import Boto3Driver

Storage.register_driver("boto3", Boto3Driver)
Storage.configure(
    {
        "s3": {
            "driver": "boto3",
            "bucket": "my-bucket",
            "region_name": "eu-central-1",
            "access_key_id": os.environ["AWS_ACCESS_KEY_ID"],
            "secret_access_key": os.environ["AWS_SECRET_ACCESS_KEY"],
        }
    },
    default_disk="s3",
)
```

The example uses explicit access keys. Omit both `access_key_id` and `secret_access_key` to use [Boto3’s credential providers](https://docs.aws.amazon.com/boto3/latest/guide/credentials.html). For an S3-compatible service, set `endpoint_url` on the disk.

S3 bulk deletes return `False` if any key fails. `delete_directory()` processes one listing page and returns `False` if more keys remain. In either case, some objects may already have been deleted.

### Use
```python
from fast_app.core.storage import Storage

await Storage.put("uploads/file.txt", b"data")
exists = await Storage.exists("uploads/file.txt")
content = await Storage.get("uploads/file.txt")
resp = await Storage.download("uploads/file.txt", inline=False)
```
