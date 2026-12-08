# Our own errors. Every error of the project comes from ProjectError.
# The errors have no text: they only carry the value that failed (for example the id of a vertex).


class ProjectError(Exception):
    """Parent class of every error of this project.
    Front: the front can catch only this class to handle all our errors, and show the error type
    and the value that failed."""


class NotFoundError(ProjectError):
    """Something that was asked for does not exist (for example a vertex id that is not in the graph)."""


class InvalidOperationError(ProjectError):
    """The action is not allowed right now (for example rebuilding a bridge that is not destroyed,
    or editing the graph after the game started)."""


class InvalidDataError(ProjectError):
    """A value is wrong or out of range (for example a repeated id or a negative time)."""
