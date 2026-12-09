from contextvars import ContextVar

# Correlates a response with server log lines; never derived from incident content.
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
