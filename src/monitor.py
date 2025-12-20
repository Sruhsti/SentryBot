import json
import os
import ssl
import socket
import requests
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlparse
from utils import parse_ssl_date
from config import load_config

class SiteMonitor:
    def __init__(self, config):
        """
        Initialize with configuration dictionary.
        Config structure:
        {
            "targets": [{"url": "...", "expected_status": 200, "ssl_min_days": 30}, ...],
            "interval_seconds": 60,
            "request_timeout": 10
        }
        """
        self.config = config
        self.targets = config.get("targets", [])
        self.interval = config.get("interval_seconds", 0)
        self.timeout = config.get("request_timeout", 10)

    def check_connectivity(self, target):
        """
        Checks HTTP status of the URL.
        Returns the status code or None if failed.
        """
        url = target.get("url")
        if not url:
            return None
            
        try:
            # Ensure URL has schema
            if not url.startswith(('http://', 'https://')):
                check_url = f"https://{url}"
            else:
                check_url = url
            
            response = requests.get(check_url, timeout=self.timeout)
            return response.status_code
        except requests.RequestException as e:
            print(f"Connectivity check failed for {url}: {e}")
            return None

    def validate_ssl(self, url):
        """
        Fetches SSL certificate and checks expiration.
        Returns the number of days until expiration.
        """
        # Parse hostname from URL
        parsed_url = urlparse(url)
        hostname = parsed_url.hostname if parsed_url.hostname else url
        
        # Strip protocol if still present in hostname (simple cleanup)
        if hostname.startswith(('http://', 'https://')):
             # This case is usually handled by urlparse but safety check
             pass

        context = ssl.create_default_context()
        try:
            conn = context.wrap_socket(
                socket.socket(socket.AF_INET),
                server_hostname=hostname,
            )
            # set timeout
            conn.settimeout(self.timeout)
        except Exception:
             # If socket creation fails
             return None

        try:
            conn.connect((hostname, 443))
            ssl_info = conn.getpeercert()
            # 'notAfter' field contains the expiry date: e.g. 'Nov 12 23:59:59 2024 GMT'
            expiry_str = ssl_info['notAfter']
            expiry_date = parse_ssl_date(expiry_str)
            
            # Use timezone-aware UTC now to match parse_ssl_date
            now_utc = datetime.now(timezone.utc)
            days_left = (expiry_date - now_utc).days
            return days_left
            
        except Exception as e:
            print(f"SSL check failed for {hostname}: {e}")
            return None
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def run_once(self):
        """
        Single iteration of checking all sites.
        """
        now_utc = datetime.now(timezone.utc)
        print(f"\n[{now_utc.strftime('%Y-%m-%d %H:%M:%S')}] Starting check for {len(self.targets)} sites...")
        
        report_data = {
            "run_at": now_utc.strftime('%Y-%m-%dT%H:%M:%SZ'), # ISO 8601 like but usually no colons in filename
            "targets_checked": 0,
            "failures": []
        }
        
        for target in self.targets:
            url = target.get("url")
            expected_status = target.get("expected_status", 200)
            ssl_min_days = target.get("ssl_min_days", 30)
            
            print(f"Checking {url}...")
            report_data["targets_checked"] += 1
            
            # 1. Check Connectivity
            status = self.check_connectivity(target)
            if status:
                print(f"  HTTP Status: {status}")
                if status != expected_status:
                     msg = f"HTTP {status} (Expected: {expected_status})"
                     self.alert(f"CRITICAL: {url} returned {msg}")
                     report_data["failures"].append({"url": url, "reason": msg})
                elif status >= 500:
                    msg = f"HTTP {status}"
                    self.alert(f"CRITICAL: {url} returned {msg}")
                    report_data["failures"].append({"url": url, "reason": msg})
            else:
                msg = "Unreachable"
                self.alert(f"CRITICAL: {url} is {msg}")
                report_data["failures"].append({"url": url, "reason": msg})

            # 2. Check SSL (only if reachable usually, but we try independent checks as per concept)
            # Only check SSL for https or raw domains (assumed https)
            days_left = self.validate_ssl(url)
            if days_left is not None:
                print(f"  SSL Expiry: {days_left} days remaining")
                if days_left < ssl_min_days:
                    msg = f"SSL expires in {days_left} days (< {ssl_min_days})"
                    self.alert(f"WARNING: {url} {msg}")
                    report_data["failures"].append({"url": url, "reason": msg})
            else:
                # If we couldn't get SSL info, might be non-SSL or error
                pass
                
        self.save_report(report_data)

    def save_report(self, data):
        """
        Save run results to JSON files in reports/ directory.
        """
        reports_dir = "reports"
        if not os.path.exists(reports_dir):
            os.makedirs(reports_dir)
            
        # 1. last_run.json
        last_run_path = os.path.join(reports_dir, "last_run.json")
        try:
            with open(last_run_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving last_run.json: {e}", file=sys.stderr)
            
        # 2. Timestamped file
        # Format: 2025-01-22T14-00-00Z.json (using hyphens for time to be safe on FS)
        # We need to reformat run_at string or parse it. 
        # data['run_at'] is 'YYYY-MM-DDTHH:MM:SZ' (from run_once)
        
        try:
            timestamp_str = data['run_at'].replace(':', '-') 
            history_path = os.path.join(reports_dir, f"{timestamp_str}.json")
            with open(history_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving history report: {e}", file=sys.stderr)

    def run(self):
        """
        Main execution loop.
        """
        try:
            if self.interval > 0:
                print(f"Running in loop mode. Interval: {self.interval}s")
                while True:
                    self.run_once()
                    time.sleep(self.interval)
            else:
                self.run_once()
        except KeyboardInterrupt:
            print("\nStopping SentryBot...")
            sys.exit(0)

    def alert(self, message):
        """
        Trigger an alert. For now, prints to stderr.
        """
        print(f"  [ALERT] {message}", file=sys.stderr)

if __name__ == "__main__":
    config = load_config()
    monitor = SiteMonitor(config)
    monitor.run()
