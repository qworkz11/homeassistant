import time

from typing import Optional
from typing import Any

from appdaemon.plugins.hass import Hass
from appdaemon.entity import Entity

from ikea_control.control_button import ControlButton
from ikea_control.control_button_interpreter import ControlButtonInterpreter
from ikea_control.entity_store import TraversableEntityStore

EVENT_ZHA_EVENT = "zha_event"

ATT_BRIGHTNESS = "brightness"
ATT_COLOR_TEMP_KELVIN = "color_temp_kelvin"
ATT_FRIENDLY_NAME = "friendly_name"
ATT_MAX_COLOR_TEMP_KELVIN = "max_color_temp_kelvin"
ATT_MIN_COLOR_TEMP_KELVIN = "min_color_temp_kelvin"

STATE_ON = "on"
STATE_OFF = "off"

DEFAULT_FLASH_TIMEOUT = 2.0
DEFAULT_FLASH_TIME_S = 0.2
DEFAULT_BRIGHTNESS_STEP = 5
DEFAULT_COLOR_TEMP_STEP = 100
DEFAULT_TURN_ON_IF_OFF = True
DEFAULT_CALLBACK_INTERVAL_S = 0.1
DEFAULT_MIN_BRIGHTNESS = 2

CONFIG_ARG_CONTROLLABLE_ENTITIES = "controllable_entities"
CONFIG_ARG_DEVICE_ID = "device_id"
CONFIG_ARG_FLASH_TIME = "flash_time_s"
CONFIG_ARG_COLOR_TEMP_STEP_K = "color_temp_step_k"
CONFIG_ARG_BRIGHTNESS_STEP = "brightness_step"
CONFIG_ARG_TURN_ON_IF_OFF = "turn_on_if_off"
CONFIG_ARG_CB_INTERVAL_S = "callback_interval_s"
CONFIG_ARG_MIN_BRIGHTNESS = "min_brightness"


class IkeaControl(Hass):
    """Configurable actions for the Ikea smart control.

    Available appdaemon config parameters:
    [Mandatory]
    - device_id (str) -> Ikea control HA device ID
    - controllable_entities (list[str]) -> Ikea smart lamp HA entity IDs, e.g. 'light.my_smart_light' (settable
        via HA UI)

    [Optional]
    - flash_time_s (float) -> Lamp off-time in case of selecting the next lamp
    - brightness_step (int) -> Value to increase/decrease lamp brightness by
    - color_temp_step_k (int) -> Value (in Kelvin) to increase/decrease lamp color temperature by
    - turn_on_if_off (bool) -> Whether to turn a selected lamp on in case it is off when selecting it
    - callback_interval_s (float) -> The interval at which a callback is called when it is registered as a
        continuous callback
    """

    def __init__(self, ad, config_model):
        super().__init__(ad, config_model)

        # Mandatory arguments:
        self._lamp_entity_ids = self.args[CONFIG_ARG_CONTROLLABLE_ENTITIES]
        self._ikea_control_device_id = self.args[CONFIG_ARG_DEVICE_ID]

        # Optional arguments:
        self._flash_time = self.args.get(CONFIG_ARG_FLASH_TIME, DEFAULT_FLASH_TIME_S)
        self._brightness_step = self.args.get(
            CONFIG_ARG_BRIGHTNESS_STEP, DEFAULT_BRIGHTNESS_STEP
        )
        self._turn_on_if_off = self.args.get(
            CONFIG_ARG_TURN_ON_IF_OFF, DEFAULT_TURN_ON_IF_OFF
        )

        self._light_color_step_k = self.args.get(
            CONFIG_ARG_COLOR_TEMP_STEP_K, DEFAULT_COLOR_TEMP_STEP
        )
        self._callback_interval_s = self.args.get(
            CONFIG_ARG_CB_INTERVAL_S, DEFAULT_CALLBACK_INTERVAL_S
        )
        self._min_brightness = self.args.get(
            CONFIG_ARG_MIN_BRIGHTNESS, DEFAULT_MIN_BRIGHTNESS
        )

        self._entity_store: Optional[TraversableEntityStore] = None
        self._button_interpreter = ControlButtonInterpreter(self._callback_interval_s)

        self._app_name = self.__class__.__name__

    def initialize(self) -> None:
        """Initializes the entity store, registers callbacks and starts listening to ZHA events."""
        self._entity_store = TraversableEntityStore(
            [self.get_entity(entity_id) for entity_id in self._lamp_entity_ids]
        )

        self._setup_callbacks(self._button_interpreter)

        self.listen_event(self._handle_zha_event, EVENT_ZHA_EVENT)
        self.log(
            f"Registered to events: {self.get_callback_entries()}"
        )  # TODO only report event names
        self.log(f"Running {self._app_name}")

    def terminate(self) -> None:
        """Stops any ongoing button callbacks and teminates the HA app."""
        self._button_interpreter.force_stop()

        self.log(f"Stopping {self._app_name}")

    def _handle_zha_event(
        self, event_type: str, data: dict[str, Any], **kwargs: Any
    ) -> None:
        self.log(f"Event received: {event_type}")
        try:
            control_button = ControlButton.map_zha_event_data(data)

            self.log(f"Button: {control_button}")
            button_interpreted = self._button_interpreter.interpret(
                control_button, self._entity_store.current_entity
            )

            self.log(f"Button {control_button} interpreted: {button_interpreted}")
        except ValueError as e:
            self.error(e)

    def _setup_callbacks(self, button_interpreter: ControlButtonInterpreter) -> None:
        button_interpreter.register_callback(
            ControlButton.PRESS_LEFT, self._set_previous_lamp
        )
        button_interpreter.register_callback(
            ControlButton.PRESS_RIGHT, self._set_next_lamp
        )
        button_interpreter.register_callback(
            ControlButton.PRESS_UP,
            lambda current_entity: self._change_brightness(
                current_entity, self._brightness_step, self._turn_on_if_off
            ),
        )
        button_interpreter.register_callback(
            ControlButton.PRESS_DOWN,
            lambda current_entity: self._change_brightness(
                current_entity, -self._brightness_step, self._turn_on_if_off
            ),
        )
        button_interpreter.register_continuous_callback(
            ControlButton.HOLD_UP,
            lambda current_entity: self._change_light_color(
                current_entity, self._light_color_step_k, True
            ),
            ControlButton.RELEASE,
        )
        button_interpreter.register_continuous_callback(
            ControlButton.HOLD_DOWN,
            lambda current_entity: self._change_light_color(
                current_entity, -self._light_color_step_k, True
            ),
            ControlButton.RELEASE,
        )
        button_interpreter.register_callback(
            ControlButton.PRESS_ON_OFF,
            lambda current_entity: current_entity.toggle(),
        )
        button_interpreter.register_continuous_callback(
            ControlButton.HOLD_ON_OFF,
            self._toggle_all,
            ControlButton.RELEASE_ON_OFF,
        )

    def _change_brightness(
        self, entity: Entity, step: int, turn_on_if_off: bool = False
    ) -> None:
        friendly_name = entity.get_state(attribute=ATT_FRIENDLY_NAME)
        old_brightness = entity.get_state(attribute=ATT_BRIGHTNESS)

        # For static devices, reading the brightness attribute returns None
        if old_brightness:
            if entity.get_state() == STATE_OFF and not turn_on_if_off:
                self.log(
                    f"Ignoring brightness change because device is off: {friendly_name}"
                )
                return

            # Specify minimum brightness to avoid the entity switching off:
            entity.turn_on(brightness=max(self._min_brightness, old_brightness + step))

            self.log(
                f"Setting brightness of {friendly_name}: {old_brightness}->{entity.get_state(attribute=ATT_BRIGHTNESS)}"
            )
        else:
            self.log(
                f"Skipping brightness change for {friendly_name}: Device does not support dimming"
            )

    def _change_light_color(
        self, entity: Entity, step_kelvin: int, turn_on_if_off: bool = False
    ) -> None:
        friendly_name = entity.get_state(attribute=ATT_FRIENDLY_NAME)

        if entity.get_state() == STATE_OFF and not turn_on_if_off:
            self.log(f"Ignoring color change because device is off: {friendly_name}")
            return

        current_kelvin = entity.get_state(attribute=ATT_COLOR_TEMP_KELVIN)

        # For devices with static light temp reading the attribute returns None:
        if current_kelvin:
            old_color_temp_kelvin = int(current_kelvin)

            new_temp_k = old_color_temp_kelvin + step_kelvin
            min_temp = entity.get_state(attribute=ATT_MIN_COLOR_TEMP_KELVIN)
            max_temp = entity.get_state(attribute=ATT_MAX_COLOR_TEMP_KELVIN)

            if new_temp_k > max_temp:
                new_temp_k = max_temp
            elif new_temp_k < min_temp:
                new_temp_k = min_temp

            entity.turn_on(color_temp_kelvin=new_temp_k)

            self.log(
                f"Set color temp (Kelvin): {friendly_name} {old_color_temp_kelvin}->{entity.get_state(attribute=ATT_COLOR_TEMP_KELVIN)}"
            )
        else:
            self.log(
                f"Skipping color temp change for {friendly_name}: Device does not support color temp changes"
            )

    def _set_previous_lamp(self, _: Optional[Entity] = None) -> Entity:
        new_current = self._entity_store.previous()
        self._set_lamp_helper(new_current)

    def _set_next_lamp(self, _: Optional[Entity] = None) -> Entity:
        new_current = self._entity_store.next()
        self._set_lamp_helper(new_current)

    def _set_lamp_helper(self, entity: Entity) -> None:
        if entity.get_state() == STATE_OFF:
            entity.turn_on()
        else:
            self._flash_lamp(entity, self._flash_time)

    def _flash_lamp(self, lamp: Entity, time_s: float) -> None:
        if lamp.get_state() == STATE_OFF:
            lamp.turn_on()

        def turn_off_and_wait() -> None:
            lamp.turn_off()
            time.sleep(time_s)

        # Turn lamp off in thread and turn on in callback once complete:
        future = self.submit_to_executor(
            turn_off_and_wait, callback=lambda _: lamp.turn_on()
        )
        future.result(timeout=DEFAULT_FLASH_TIMEOUT)

    def _toggle_all(self, _: Optional[Entity]) -> None:
        lamp_states = [
            lamp.get_state() == STATE_ON for lamp in self._entity_store.entities
        ]

        # If all entities are on, turn all entities off:
        if all(lamp_states):
            for lamp in self._entity_store.entities:
                lamp.turn_off()
        # If no or just a subset of entities are on, turn all entities on:
        else:
            for lamp in self._entity_store.entities:
                lamp.turn_on()
