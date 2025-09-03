from enum import Enum
from typing import Any

COMMAND_TOGGLE = "toggle"
COMMAND_PRESS = "press"
COMMAND_STEP_WITH_ON_OFF = "step_with_on_off"
COMMAND_STEP = "step"
COMMAND_HOLD = "hold"
COMMAND_MOVE = "move"
COMMAND_MOVE_WITH_ON_OFF = "move_with_on_off"
COMMAND_RELEASE = "release"
COMMAND_STOP = "stop"
COMMAND_STOP_WITH_ON_OFF = "stop_with_on_off"
COMMAND_MOVE_TO_LEVEL_WITH_ON_OFF = "move_to_level_with_on_off"

class ControlButton(str, Enum):
    PRESS_ON_OFF = "PRESS_ON_OFF"
    HOLD_ON_OFF = "HOLD_ON_OFF"
    PRESS_LEFT = "PRESS_LEFT"
    HOLD_LEFT = "HOLD_LEFT"
    PRESS_RIGHT = "PRESS_RIGHT"
    HOLD_RIGHT = "HOLD_RIGHT"
    PRESS_UP = "PRESS_UP"
    HOLD_UP = "HOLD_UP"
    PRESS_DOWN = "PRESS_DOWN"
    HOLD_DOWN = "HOLD_DOWN"
    RELEASE = "RELEASE"
    RELEASE_ON_OFF = "RELEASE_ON_OFF" # Middle button long-press release

    def map_zha_event_data(data: dict[str: Any]) -> "ControlButton":
        """Maps ZHA event commands to ControlButtons.

        Args:
            data: ZHA event data

        Raises:
            KeyError: If the provided data lacks 'command' or 'params' key
            ValueError: If the command in the provided data is unknown

        Returns:
            Mapped ControlButton
        """
        if any([required_key in data.keys() for required_key in ["command, params"]]):
            raise KeyError(
                f"Failed to map ZHA event to ControlButton: Required key not found in event data ({data})"
            )

        if data["command"] == COMMAND_TOGGLE:
            return ControlButton.PRESS_ON_OFF
        if data["command"] == COMMAND_PRESS:
            if data["params"]["param1"] == 256:
                return ControlButton.PRESS_RIGHT
            elif data["params"]["param1"] == 257:            
                return ControlButton.PRESS_LEFT

            return ControlButton.RELEASE_ON_OFF
        if data["command"] == COMMAND_STEP:
                return ControlButton.PRESS_DOWN
            
        if data["command"] == COMMAND_STEP_WITH_ON_OFF:
            return ControlButton.PRESS_UP
            
        if data["command"] == COMMAND_HOLD:
            if data["params"]["param1"] == 3328:
                return ControlButton.HOLD_RIGHT
                
            return ControlButton.HOLD_LEFT
            
        if data["command"] == COMMAND_MOVE:
            return ControlButton.HOLD_DOWN
            
        if data["command"] == COMMAND_MOVE_WITH_ON_OFF:
            return ControlButton.HOLD_UP
        
        if data["command"] == COMMAND_RELEASE:
            return ControlButton.RELEASE
        
        if data["command"] == COMMAND_STOP:
            return ControlButton.RELEASE
        
        if data["command"] == COMMAND_STOP_WITH_ON_OFF:
            return ControlButton.RELEASE
        
        if data["command"] == COMMAND_MOVE_TO_LEVEL_WITH_ON_OFF:
            return ControlButton.HOLD_ON_OFF
    
        raise ValueError(f"Failed to map ZHA event to ControlButton: Unknowd command received ({data["command"]})")
