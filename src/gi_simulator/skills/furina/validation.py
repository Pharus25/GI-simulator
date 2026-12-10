"""校验角色使用的上游参数与名称，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import DEFINITION, TALENT_NAMES, TERMS

def validate_data(directory):
    DEFINITION.validate_components(directory)
    validate_character_names('furina', directory, talents=TALENT_NAMES, terms=TERMS)
