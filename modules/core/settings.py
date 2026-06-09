"""
Settings module for the PLC Logger.
This module handles loading and parsing the configuration from settings.yaml.
It supports robust path resolution to find the config file in different environments.
"""
import yaml
import os
import sys

# Robust path resolution for settings.yaml
def _find_config():
    """
    Locate the settings.yaml file using multiple strategies.
    
    1. Check relative to this file.
    2. Check relative to the current working directory.
    3. Check relative to the main script/executable.
    
    Returns:
        str: Absolute path to the configuration file.
    """
    # 1. Check relative to this file (up 2 levels from modules/core/settings.py)
    root_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    p1 = os.path.join(root_path, "settings.yaml")
    if os.path.exists(p1): return p1
    
    # 2. Check relative to current working directory
    p2 = os.path.join(os.getcwd(), "settings.yaml")
    if os.path.exists(p2): return p2
    
    # 3. Check relative to the main script/executable
    p3 = os.path.join(os.path.abspath(os.path.dirname(sys.argv[0])), "settings.yaml")
    if os.path.exists(p3): return p3
    
    return p1 # Fallback

CONFIG_PATH = _find_config()


class ConfigError(Exception):
    """Exception raised for errors in the configuration loading process."""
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
<<<<<<< Updated upstream:modules/core/settings.py

try:
    MACHINE_NAME = config.get("MACHINE_NAME", "Unknown_PLC")
    NOTIFICATIONS_ENABLED = config.get("NOTIFICATIONS_ENABLED", False)
    AGENTS = config.get("AGENTS", [])
except Exception as e:
    print(f"Warning: Could not load extra settings: {e}")
    MACHINE_NAME = "Unknown_PLC"
    NOTIFICATIONS_ENABLED = False
    AGENTS = []
=======
>>>>>>> Stashed changes:modules/settings.py

try:
    AGENTS = config.get("AGENTS", [])  # Optional: list of machine agents for the Global Dashboard
except Exception:
    AGENTS = []

# Optional: API key for securing data_api.py remote endpoints.
# None or empty string means authentication is disabled (safe for local-only deployments).
DATA_API_KEY: str | None = config.get("DATA_API_KEY") or None

print("Config has been successfully loaded.")
print("")
