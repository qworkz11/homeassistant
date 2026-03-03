from appdaemon.entity import Entity
from ikea_control.round_robin_counter import RoundRobinCounter

from typing import Any


class TraversableEntityStore:
    """Holds a number of entities of which one is selected."""

    def __init__(self, entities: list[Entity]):
        """Constructor.

        Args:
            entities: List of entities to be managed by the store.
        """
        self._entities = entities
        self._current_idx = RoundRobinCounter(maximum=len(entities) - 1, start=0)

    @property
    def current_entity(self) -> Entity:
        """Currently selected entity.

        Returns:
            Current entity
        """
        return self._entities[self._current_idx.count]

    @property
    def entities(self) -> list[Entity]:
        return self._entities

    @entities.setter
    def entities(self, _: Any) -> None:
        raise NotImplementedError("Setting entities is not implemented")

    def next(self) -> Entity:
        """Set the next entitiy in the list as the current one and return it.

        Returns:
            Current entity after update
        """
        self._current_idx.increase()
        return self.current_entity

    def previous(self) -> Entity:
        """Set the previous entity in the list as the current one and return it.

        Returns:
            Current entity after update
        """
        self._current_idx.decrease()
        return self.current_entity
