from typing import Callable, Optional
from dataclasses import dataclass
from ikea_control.control_button import ControlButton
from appdaemon.entity import Entity
from threading import Thread
import time


class ControlButtonInterpreter:
    """Class which handles button presses and their registered callbacks."""

    @dataclass
    class ContinuousCallback:
        callback: Callable[[Optional[Entity]], None]
        stop_button: ControlButton

    def __init__(
        self, callback_interval_s: float, continuous_callback_timeout_s: float = 60.0
    ):
        self._interval_s = callback_interval_s
        self._continous_callback_timeout = continuous_callback_timeout_s

        self._callback_map: dict[ControlButton, Callable[[Optional[Entity]]], None] = (
            dict()
        )
        self._continuous_callback_map: dict[
            ControlButton, ControlButtonInterpreter.ContinuousCallback
        ] = dict()

        self._run_thread = False
        self._active_thread: Optional[Thread] = None
        self._wait_for_button: Optional[ControlButton] = None

    def interpret(self, button: ControlButton, current_entity: Entity) -> bool:
        """Interprets a button and exectutes an action based on the internal state of the button interpreter.

        2 cases:
            1) Simple callbacks: Registered via register_callback(). Executed if registered for the incoming button press
                and if there is no continuous callback ongoing.
            2) Continuous callbacks: Registered via register_continuous_callback(). Executed if registered for the incoming
                button. The callback registered will be executed until a release button is received (or the timeout is exceeded).
                While a continuous callback is executed all but the release button will be ignored.

        Args:
            button: Button
            current_entity: Entitiy to act on. Can be managed by an EntityStore instance

        Raises:
            TimeoutError: In case a continuous callback times out before its release button is received

        Returns:
            True if the button was interpreted, else false
        """
        button_interpreted = False

        # If we are currently waiting for a button either ignore the button (if it's not the one we are waiting for)
        # or stop the ongoint execution:
        if self._wait_for_button != None:
            if button != self._wait_for_button:
                # Button not interpreted
                return False
            else:
                self._stop_continuous_callback()
                return True

        # If we are currently not waiting for a button and the input button is a simple action, execute it:
        if button in self._callback_map:
            self._callback_map[button](current_entity)
            button_interpreted = True

        elif button in self._continuous_callback_map:

            def task_executor() -> None:
                """Helper to execute a callback continuously with a certain frequency.

                Raises:
                    TimeoutError: In case this function is not stopped before the continuous timeout runs out.
                """
                start = time.time()
                while self._run_thread:
                    self._continuous_callback_map[button].callback(current_entity)
                    last_execution = time.time()

                    # Don't sleep here so that we notice changes in self._run_thread immediately:
                    while time.time() - last_execution < self._interval_s:
                        continue

                    if (
                        timout_time := time.time() - start
                        >= self._continous_callback_timeout
                    ):
                        self._stop_continuous_callback()
                        raise TimeoutError(
                            f"Continuous callback timed out after {timout_time}"
                        )

            self._run_thread = True
            self._wait_for_button = self._continuous_callback_map[button].stop_button
            self._active_thread = Thread(target=task_executor)

            self._active_thread.start()

            button_interpreted = True

        else:
            button_interpreted = False

        return button_interpreted

    def register_callback(
        self, button: ControlButton, callback: Callable[[Entity], None]
    ) -> None:
        """Register a new callback. Fails if the callback is already registered as a continuous callback.

        Args:
            button: Trigger for the callback
            callback: Callback

        Raises:
            KeyError: In case the callback is already registered as a continuous callback
        """
        if button in self._continuous_callback_map:
            raise KeyError(
                f"Failed to add callback for button {button}: Button already registered as continuous callback"
            )

        self._callback_map[button] = callback

    def register_continuous_callback(
        self,
        button: ControlButton,
        callback: Callable[[Entity], None],
        stop_button: ControlButton,
    ) -> None:
        """Register a new continuous callback. Fails if the callback is already registered as a normal (non-continuous) callback.

        Args:
            button: Trigger for the callback
            callback: Callback
            stop_button: Stop trigger

        Raises:
            KeyError: In case the callback is already registered as a normal (non-continuous) callback
        """
        if button in self._callback_map:
            raise KeyError(
                f"Failed to add callback for button {button}: Button already registered as normal callback"
            )

        self._continuous_callback_map[button] = (
            ControlButtonInterpreter.ContinuousCallback(callback, stop_button)
        )

    def force_stop(self) -> None:
        if self._active_thread != None and self._active_thread.is_alive():
            self._stop_continuous_callback()

    def _stop_continuous_callback(self) -> None:
        self._run_thread = False
        self._active_thread.join()

        self._wait_for_button = None
        self._active_thread = None
