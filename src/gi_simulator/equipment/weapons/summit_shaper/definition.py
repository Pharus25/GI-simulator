"""斫峰之刃：身份与机制索引；被动「金璋皇极」见 ``equipment/weapons/golden_majesty.py``。"""
from ..golden_majesty import mechanisms, passive_summary  # noqa: F401  (registration loader)

SOURCE = 'weapon:summitshaper'
KEY = 'summitshaper'
IDENTITY = 11504

MECHANISMS = mechanisms(KEY)
