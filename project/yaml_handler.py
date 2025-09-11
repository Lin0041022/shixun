import yaml
import os
from typing import Dict, Any, Optional


class YAMLHandler:
    """YAML文件处理类，用于读取和保存YAML配置文件"""
    
    def __init__(self):
        """初始化YAML处理器"""
        pass
    
    def load_yaml(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        加载YAML文件
        
        Args:
            file_path (str): YAML文件路径
            
        Returns:
            Optional[Dict[str, Any]]: 解析后的YAML数据，失败时返回None
        """
        try:
            if not os.path.exists(file_path):
                print(f"文件不存在: {file_path}")
                return None
                
            with open(file_path, 'r', encoding='utf-8') as file:
                data = yaml.safe_load(file)
                print(f"成功加载YAML文件: {file_path}")
                return data
                
        except yaml.YAMLError as e:
            print(f"YAML解析错误: {e}")
            return None
        except Exception as e:
            print(f"加载YAML文件时出错: {e}")
            return None
    
    def save_yaml(self, file_path: str, data: Dict[str, Any], backup: bool = True) -> bool:
        """
        保存数据到YAML文件
        
        Args:
            file_path (str): 目标YAML文件路径
            data (Dict[str, Any]): 要保存的数据
            backup (bool): 是否创建备份文件
            
        Returns:
            bool: 保存是否成功
        """
        try:
            # 创建备份文件
            if backup and os.path.exists(file_path):
                backup_path = f"{file_path}.backup"
                self._create_backup(file_path, backup_path)
            
            # 确保目录存在
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # 保存YAML文件
            with open(file_path, 'w', encoding='utf-8') as file:
                yaml.dump(data, file, default_flow_style=False, 
                         allow_unicode=True, sort_keys=False, indent=2)
            
            print(f"成功保存YAML文件: {file_path}")
            return True
            
        except Exception as e:
            print(f"保存YAML文件时出错: {e}")
            return False
    
    def _create_backup(self, original_path: str, backup_path: str) -> bool:
        """
        创建备份文件
        
        Args:
            original_path (str): 原始文件路径
            backup_path (str): 备份文件路径
            
        Returns:
            bool: 备份是否成功
        """
        try:
            import shutil
            shutil.copy2(original_path, backup_path)
            print(f"创建备份文件: {backup_path}")
            return True
        except Exception as e:
            print(f"创建备份文件时出错: {e}")
            return False
    
    def update_yaml(self, file_path: str, updates: Dict[str, Any], backup: bool = True) -> bool:
        """
        更新YAML文件中的特定字段
        
        Args:
            file_path (str): YAML文件路径
            updates (Dict[str, Any]): 要更新的字段和值
            backup (bool): 是否创建备份文件
            
        Returns:
            bool: 更新是否成功
        """
        try:
            # 加载现有数据
            existing_data = self.load_yaml(file_path)
            if existing_data is None:
                print(f"无法加载现有YAML文件: {file_path}")
                return False
            
            # 更新数据
            existing_data.update(updates)
            
            # 保存更新后的数据
            return self.save_yaml(file_path, existing_data, backup)
            
        except Exception as e:
            print(f"更新YAML文件时出错: {e}")
            return False
    
    def get_yaml_value(self, file_path: str, key: str, default: Any = None) -> Any:
        """
        获取YAML文件中指定键的值
        
        Args:
            file_path (str): YAML文件路径
            key (str): 键名
            default (Any): 默认值
            
        Returns:
            Any: 键对应的值，如果不存在则返回默认值
        """
        try:
            data = self.load_yaml(file_path)
            if data is None:
                return default
            
            # 支持嵌套键，如 "train.epochs"
            keys = key.split('.')
            value = data
            
            for k in keys:
                if isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default
            
            return value
            
        except Exception as e:
            print(f"获取YAML值时出错: {e}")
            return default
    
    def set_yaml_value(self, file_path: str, key: str, value: Any, backup: bool = True) -> bool:
        """
        设置YAML文件中指定键的值
        
        Args:
            file_path (str): YAML文件路径
            key (str): 键名
            value (Any): 要设置的值
            backup (bool): 是否创建备份文件
            
        Returns:
            bool: 设置是否成功
        """
        try:
            # 加载现有数据
            existing_data = self.load_yaml(file_path)
            if existing_data is None:
                existing_data = {}
            
            # 支持嵌套键，如 "train.epochs"
            keys = key.split('.')
            current = existing_data
            
            # 创建嵌套结构
            for k in keys[:-1]:
                if k not in current:
                    current[k] = {}
                current = current[k]
            
            # 设置值
            current[keys[-1]] = value
            
            # 保存更新后的数据
            return self.save_yaml(file_path, existing_data, backup)
            
        except Exception as e:
            print(f"设置YAML值时出错: {e}")
            return False
    
    def validate_yaml(self, file_path: str) -> bool:
        """
        验证YAML文件格式是否正确
        
        Args:
            file_path (str): YAML文件路径
            
        Returns:
            bool: 文件格式是否正确
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                yaml.safe_load(file)
            return True
        except yaml.YAMLError:
            return False
        except Exception:
            return False
    
    def get_yaml_keys(self, file_path: str) -> list:
        """
        获取YAML文件中的所有顶级键
        
        Args:
            file_path (str): YAML文件路径
            
        Returns:
            list: 顶级键列表
        """
        try:
            data = self.load_yaml(file_path)
            if data is None:
                return []
            
            if isinstance(data, dict):
                return list(data.keys())
            else:
                return []
                
        except Exception as e:
            print(f"获取YAML键时出错: {e}")
            return []
    
    def merge_yaml(self, file_path: str, new_data: Dict[str, Any], backup: bool = True) -> bool:
        """
        将新数据合并到现有YAML文件中（深度合并）
        
        Args:
            file_path (str): YAML文件路径
            new_data (Dict[str, Any]): 要合并的新数据
            backup (bool): 是否创建备份文件
            
        Returns:
            bool: 合并是否成功
        """
        try:
            # 加载现有数据
            existing_data = self.load_yaml(file_path)
            if existing_data is None:
                existing_data = {}
            
            # 深度合并
            merged_data = self._deep_merge(existing_data, new_data)
            
            # 保存合并后的数据
            return self.save_yaml(file_path, merged_data, backup)
            
        except Exception as e:
            print(f"合并YAML文件时出错: {e}")
            return False
    
    def _deep_merge(self, dict1: Dict, dict2: Dict) -> Dict:
        """
        深度合并两个字典
        
        Args:
            dict1 (Dict): 第一个字典
            dict2 (Dict): 第二个字典
            
        Returns:
            Dict: 合并后的字典
        """
        result = dict1.copy()
        
        for key, value in dict2.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result
