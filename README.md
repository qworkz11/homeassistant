# Home Assistant - Appdaemon Apps

For app structure & apps.yaml configuration, see [Writing AppDeamon Apps](https://appdaemon.readthedocs.io/en/latest/APPGUIDE.html#appdir-structure).

Parent folder for each app directory on the HA server: `/root/addon_configs/*_appdaemon/apps`. E.g.:
```
/root/.../apps
    |-ikea_control
        |- __init__.py
        |- apps.yaml
        |- ikea_control.py
        |...
    
```