"""WeChat routing policy. Invalid settings fail closed."""
CONF_WECHAT_ROUTING_POLICY = "wechat_routing_policy"
ROUTING_POLICIES = ("auto", "agent", "fast")
DEFAULT_AGENT = "conversation.home_assistant"


def normalize_routing_policy(value: object) -> str:
    if value is None:
        return "auto"
    return value if isinstance(value, str) and value in ROUTING_POLICIES else "agent"


def allow_fast_query(agent_id: str, policy: str) -> bool:
    """Explicit fast mode is administrator opt-in to default HA intent execution."""
    policy = normalize_routing_policy(policy)
    return policy == "fast" or (policy == "auto" and agent_id.strip() == DEFAULT_AGENT)
