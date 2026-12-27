"""Read display metadata without making mesh operations depend on imported labels."""


def _is_text_error(exc):
    return (isinstance(exc, (UnicodeError, AttributeError)) or
            'utf8 conversion failure' in str(exc).lower() or
            'utf-8 conversion failure' in str(exc).lower())


def _read_text(obj, attr):
    value = getattr(obj, attr)
    if not isinstance(value, str) or not value:
        raise UnicodeError('Missing or invalid object text')
    value.encode('utf-8', 'strict')
    return value


def source_label(obj, log=None):
    """Preserve valid Unicode; fall back to Name, then a neutral mesh label.

    Only text/attribute errors are recoverable here. Geometry and document
    errors must still propagate to the operation's normal error handling.
    """
    try:
        return _read_text(obj, 'Label')
    except Exception as exc:
        if not _is_text_error(exc):
            raise
        if log is not None:
            log('Source label unreadable; using internal object name. ' + str(exc))
    try:
        return _read_text(obj, 'Name')
    except Exception as exc:
        if not _is_text_error(exc):
            raise
    return 'Mesh'
