from fast_app import Factory, Model

# For the examples below, import Faker, Function and Value from fast_app.contracts.factory.
# Replace Model with your specific model for more precise type hints.


class NewClass(Factory[Model]):

    # Define default attributes here
    # example_field = Faker("name")
    # constant_field = Value("Always the same")
    # computed_field = Function(lambda: "value")
    ...
