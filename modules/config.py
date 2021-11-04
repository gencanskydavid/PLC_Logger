import yaml
CONFIG_PATH = "./config.yaml"

class ConfigError(Exception):
    pass

try:
    with open(CONFIG_PATH, 'r') as stream:
        config = yaml.safe_load(stream)
except FileNotFoundError as e:
    raise ConfigError("config.yaml could not been found.")
except Exception as e:
    raise ConfigError(e)

try:
    ROBOT_SELECTED = config["ROBOT_SELECTED"]
    if not isinstance(ROBOT_SELECTED, bool):
        raise ConfigError("ROBOT_SELECTED setting can be only True or False")
except KeyError as e:
    raise ConfigError("ROBOT_SELECTED setting is not defined in config file. Check the config file")
except Exception as e:
    raise ConfigError("ROBOT_SELECTED setting could not been loaded. Check the config file")

print("Config has been successfully loaded.")
print("Settings:")
print(f"\tROBOT_SELECTED: {ROBOT_SELECTED}")
print("")
