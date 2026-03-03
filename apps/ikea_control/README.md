# Ikea Smart Home Controller App

Features:
* Listen to button press events:
  * Short press on/off
  * Long on/off
  * Short press left
  * Llong left
  * Short press right
  * Long right
  * Short press up
  * Long up
  * Short press down
  * Long down
* Press left/right short to traverse through the registered lamps
* The selected lamp flashes upon selection
* Control the brightness (short up/down) and light color (long up/down) of the currently selected lamp
  * These funcitons are unavailable for static (non-dimmable, static color) devices
* Switch on/off the currently selected lamp (short on/off)
* Toggle all registered lamps (long on/off):
  * If at least one lamp is on: Turn all lamps on
  * If all lamps are on: Turn all lamps off
  * (currently not working as intended)

Controllable entities (Ikea smart lamps) can be set in the `apps.yaml` (`configurable_entities` parameter). The Ikea control device ID must be entered in the YAML file as well.

Currently, the actions executed upon button press are hard-coded.

## Configuration

To configure, edit add/edit `ikea_control/apps.yaml`:
```yaml
<App name>:
  module: ikea_control.ikea_control
  class: IkeaControl
  device_id: <Ikea control device ID>
  controllable_entities:
    - <e.g. light.lamp_1>
    - ...
  flash_time_s: 0.4
  brightness_step: 10
  color_temp_step_k: 100
  turn_on_if_off: true
  min_brightness: 2
```

To find out the device ID of the Ikea control, select the device on the HA Web UI. The device ID is part of the URL.

## Button mapping
![button-mapping](../../assets/image.png)

Button mapping ((1) short press, (2) long press):
Center button (1):
1. `'toggle' [0]`
2. `'toggle []` -> `release` -> `'move_to_level_with_on_off' [245]` -> `'press' [2, 0, 0]`

Right button (2):
1. `'press' [256, 13, 0]`
2. `'hold' 3328, 0` -> `'release'`

Down button (3):
1. `'step' [1, 43, 5, 0, 0]`
2. `'move' [1, 84, 0, 0]` -> `'stop' [0 ,0]`

Left button (4):
1. `'press' [257, 13, 0]`
2. `'hold' [3329, 0]'` -> `'release'`

Up button (5):
1. `'step_with_on_off' [0, 43, 5]`
2. `'move_with_on_off' [0, 84]` -> `'stop_with_on_off'`