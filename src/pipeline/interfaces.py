"""Интерфейсы для пайплайна"""

from abc import ABC, abstractmethod
from typing import List, TypeVar, Generic

T = TypeVar('T')
U = TypeVar('U')


class IPipelineStep(ABC, Generic[T, U]):
    """
    Интерфейс для шага пайплайна
    Каждый шаг принимает входные данные T и возвращает U
    """

    @abstractmethod
    def process(self, input_data: T) -> U:
        """Обрабатывает входные данные и возвращает результат"""
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Возвращает имя шага (для логирования и отладки)"""
        pass


class IPipeline(ABC, Generic[T, U]):
    """
    Интерфейс для пайплайна
    Последовательно применяет шаги к входным данным
    """

    @abstractmethod
    def execute(self, input_data: T) -> U:
        """Выполняет пайплайн"""
        pass

    @abstractmethod
    def get_steps(self) -> List[IPipelineStep]:
        """Возвращает список шагов пайплайна"""
        pass