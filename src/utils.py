import re
from datetime import datetime, timezone

def parse_ssl_date(date_str: str) -> datetime:
    """
    Parses an SSL certificate expiry date string into a datetime object using Regex.
    Expected format examples:
    - 'Dec 14 23:59:59 2024 GMT' (Standard OpenSSL)
    - '2024-12-14T23:59:59Z' (ISO 8601)
    """
    # Regex for standard OpenSSL format: Month Day HH:MM:SS Year GMT
    # Example: Dec 14 23:59:59 2024 GMT
    openssl_pattern = r"([A-Za-z]{3})\s+(\d{1,2})\s+(\d{2}:\d{2}:\d{2})\s+(\d{4})\s+GMT"
    
    match = re.search(openssl_pattern, date_str)
    
    if match:
        month_str, day, time_str, year = match.groups()
        # Convert month name to number
        try:
            date_obj = datetime.strptime(f"{month_str} {day} {time_str} {year}", "%b %d %H:%M:%S %Y")
            return date_obj.replace(tzinfo=timezone.utc)
        except ValueError as e:
            raise ValueError(f"Failed to parse date parts: {e}")

    # Fallback or other formats could be added here
    # For now, we stick to the requirement of showcasing Regex
    raise ValueError(f"Date format not recognized: {date_str}")
