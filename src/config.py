import argparse
import yaml
import json
import os
import sys

def load_config(args=None):
    """
    Load configuration from CLI arguments, config file, and defaults.
    """
    parser = argparse.ArgumentParser(description="SentryBot: Automated Infrastructure Monitor")
    
    parser.add_argument("--config", help="Path to configuration file (yaml/json)")
    parser.add_argument("--interval", type=int, help="Monitoring interval in seconds")
    parser.add_argument("--timeout", type=int, help="Request timeout in seconds")
    
    # Parse CLI args
    parsed_args = parser.parse_args(args)
    
    # Default Config
    config = {
        "targets": [],
        "interval_seconds": 0,  # 0 means run once
        "request_timeout": 10
    }
    
    # Load from file if provided
    if parsed_args.config:
        try:
            with open(parsed_args.config, 'r') as f:
                if parsed_args.config.endswith(('.yaml', '.yml')):
                    file_config = yaml.safe_load(f)
                elif parsed_args.config.endswith('.json'):
                    file_config = json.load(f)
                else:
                    print(f"Error: Unsupported config file format: {parsed_args.config}", file=sys.stderr)
                    sys.exit(1)
                
                if file_config:
                    config.update(file_config)
        except FileNotFoundError:
            print(f"Error: Config file not found: {parsed_args.config}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"Error parsing config file: {e}", file=sys.stderr)
            sys.exit(1)

    # CLI overrides
    if parsed_args.interval is not None:
        config["interval_seconds"] = parsed_args.interval
    if parsed_args.timeout is not None:
        config["request_timeout"] = parsed_args.timeout
        
    # Backwards compatibility: Load from ENV if no targets in config
    if not config["targets"]:
        targets_env = os.environ.get("TARGET_URLS", "")
        if targets_env:
            url_list = [url.strip() for url in targets_env.split(",") if url.strip()]
            # Convert simple list to list of dicts with defaults
            config["targets"] = [
                {"url": url, "expected_status": 200, "ssl_min_days": 30} 
                for url in url_list
            ]
            
    # Final validation
    if not config["targets"]:
         print("Warning: No targets specified in config or environment variables.", file=sys.stderr)
         
    return config

