"""校验角色使用的上游参数，调用时才读取资源。"""
from .definition import DEFINITION

def validate_data(directory):
    DEFINITION.validate_components(directory)
