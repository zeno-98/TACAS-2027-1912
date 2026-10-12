"""Runtime checks preserve the legacy exact-type contract."""


def require_type(wanted_type, sample):
    if not isinstance(wanted_type, type):
        raise TypeError(f"Expected a type, got {type(wanted_type)}")
    if type(sample) is not wanted_type:
        raise TypeError(f"TypeError! want:{wanted_type} get:{type(sample)}")


def require_enum(enum, element):
    if not isinstance(element, enum):
        raise TypeError(f"TypeError! {element} is not an element of {enum}")


