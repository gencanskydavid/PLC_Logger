import yaml
import os
import sys

CONFIG_PATH = os.path.abspath(os.path.dirname(sys.argv[0]))  + "\settings.yaml"


class ConfigError(Exception):
    pass

try:
    with open(CONFIG_PATH, 'r') as stream:
        config = yaml.safe_load(stream)
except FileNotFoundError as e:
    raise ConfigError("settings.yaml could not been found.")
except Exception as e:
    raise ConfigError(e)

try:
    DEVICE = config["DEVICE"]
except KeyError as e:
    raise ConfigError("DEVICE setting is not defined in config file. Check the config file")
except Exception as e:
    raise ConfigError("DEVICE setting could not been loaded. Check the config file")

try:
    PROCESS_TEXT_DIC = config["PROCESS_TEXT_DIC"]
except KeyError as e:
    raise ConfigError("PROCESS_TEXT_DIC setting is not defined in config file. Check the config file")
except Exception as e:
    raise ConfigError("PROCESS_TEXT_DIC setting could not been loaded. Check the config file")

try:
    MODEL_TEXT_DIC = config["MODEL_TEXT_DIC"]
except KeyError as e:
    raise ConfigError("MODEL_TEXT_DIC setting is not defined in config file. Check the config file")
except Exception as e:
    raise ConfigError("MODEL_TEXT_DIC setting could not been loaded. Check the config file")

try:
    EVENT_CODE_DIC = config["EVENT_CODE_DIC"]
except KeyError as e:
    raise ConfigError("EVENT_CODE_DIC setting is not defined in config file. Check the config file")
except Exception as e:
    raise ConfigError("EVENT_CODE_DIC setting could not been loaded. Check the config file")

try:
    EVENT_PRINT_LIST = config["EVENT_PRINT_LIST"]
except KeyError as e:
    raise ConfigError("EVENT_PRINT_LIST setting is not defined in config file. Check the config file")
except Exception as e:
    raise ConfigError("EVENT_PRINT_LIST setting could not been loaded. Check the config file")

try:
    EVENT_TEXT_DIC = config["EVENT_TEXT_DIC"]
except KeyError as e:
    raise ConfigError("EVENT_TEXT_DIC setting is not defined in config file. Check the config file")
except Exception as e:
    raise ConfigError("EVENT_TEXT_DIC setting could not been loaded. Check the config file")

try:
    PORT = config["PORT"]
except KeyError as e:
    raise ConfigError("PORT setting is not defined in config file. Check the config file")
except Exception as e:
    raise ConfigError("PORT setting could not been loaded. Check the config file")    

try:
    SHOW_TERMINAL = config["SHOW_TERMINAL"]
except KeyError as e:
    raise ConfigError("SHOW_TERMINAL setting is not defined in config file. Check the config file")
except Exception as e:
    raise ConfigError("SHOW_TERMINAL setting could not been loaded. Check the config file")    


print("Config has been successfully loaded.")
print("")
