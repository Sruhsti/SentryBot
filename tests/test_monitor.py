import pytest
from unittest.mock import MagicMock, patch, mock_open
import os
import json
from src.monitor import SiteMonitor
from src.utils import parse_ssl_date
from datetime import datetime, timezone

# --- Test Utilities (Regex) ---

def test_parse_ssl_date_valid():
    """Test parsing a standard OpenSSL date string."""
    date_str = "Dec 14 23:59:59 2024 GMT"
    expected = datetime(2024, 12, 14, 23, 59, 59, tzinfo=timezone.utc)
    assert parse_ssl_date(date_str) == expected

def test_parse_ssl_date_invalid():
    """Test that invalid formats raise ValueError."""
    with pytest.raises(ValueError):
        parse_ssl_date("Invalid Date String")

# --- Test SiteMonitor Class ---

@pytest.fixture
def monitor_config():
    return {
        "targets": [{"url": "example.com", "expected_status": 200, "ssl_min_days": 30}],
        "interval_seconds": 0,
        "request_timeout": 5
    }

@pytest.fixture
def monitor(monitor_config):
    return SiteMonitor(monitor_config)

def test_check_connectivity_success(monitor, mocker):
    """Test connectivity check returns status code."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mocker.patch('requests.get', return_value=mock_response)

    status = monitor.check_connectivity(monitor.targets[0])
    assert status == 200

def test_check_connectivity_404(monitor, mocker):
    """Test handling of 404 status."""
    mock_response = MagicMock()
    mock_response.status_code = 404
    mocker.patch('requests.get', return_value=mock_response)

    # Note: 404 is still a valid status check result, logic decides if it's an alert
    status = monitor.check_connectivity({"url": "example.com/notfound"})
    assert status == 404

def test_check_connectivity_failure(monitor, mocker):
    """Test handling of network exceptions."""
    import requests
    mocker.patch('requests.get', side_effect=requests.RequestException("Connection Error"))
    
    status = monitor.check_connectivity(monitor.targets[0])
    assert status is None

def test_validate_ssl_expiry(monitor, mocker):
    """Test SSL validation logic with mocked socket."""
    # Mock the entire SSL context manager chain
    mock_context = MagicMock()
    mock_sock = MagicMock()
    mock_context.wrap_socket.return_value = mock_sock
    
    # Mock getpeercert to return a known date
    # Let's say it expires in 2030 (far future)
    mock_sock.getpeercert.return_value = {'notAfter': 'Jan 01 12:00:00 2030 GMT'}
    
    mocker.patch('ssl.create_default_context', return_value=mock_context)
    mocker.patch('socket.socket') # Mock socket creation too

    days = monitor.validate_ssl("example.com")
    assert days is not None
    assert days > 365 # Should be plenty of days

def test_alert_logic_unexpected_status(monitor, mocker, capsys):
    """Test that unexpected status code triggers alert."""
    # Update config target to expect 200
    monitor.targets = [{"url": "example.com", "expected_status": 200, "ssl_min_days": 30}]
    
    # Mock check_connectivity to return 404
    monitor.check_connectivity = MagicMock(return_value=404)
    # Mock validate_ssl to return safe value
    monitor.validate_ssl = MagicMock(return_value=100)
    
    # Mock save_report to avoid file I/O
    monitor.save_report = MagicMock()
    
    monitor.run_once()
    
    captured = capsys.readouterr()
    assert "CRITICAL" in captured.err
    assert "Expected: 200" in captured.err

def test_alert_logic_ssl_expiry(monitor, mocker, capsys):
    """Test that low SSL days triggers alert."""
    monitor.targets = [{"url": "example.com", "expected_status": 200, "ssl_min_days": 30}]
    monitor.check_connectivity = MagicMock(return_value=200)
    
    # Mock validate_ssl to return 10 days
    monitor.validate_ssl = MagicMock(return_value=10)
    
    # Mock save_report
    monitor.save_report = MagicMock()
    
    monitor.run_once()
    
    captured = capsys.readouterr()
    assert "WARNING" in captured.err
    assert "expires in 10 days" in captured.err

def test_save_report(monitor, mocker):
    """Test that save_report writes to correct files."""
    data = {
        "run_at": "2024-01-01T12:00:00Z",
        "targets_checked": 1,
        "failures": []
    }
    
    mocker.patch("os.path.exists", return_value=False)
    mocker.patch("os.makedirs")
    
    mock_file = mock_open()
    with patch("builtins.open", mock_file):
        monitor.save_report(data)
        
    # Check if reports dir creation was called
    os.makedirs.assert_called_with("reports")
    
    # Check if files were opened (should be called twice: last_run.json and timestamped)
    assert mock_file.call_count == 2
    
    # Check filenames
    args_list = mock_file.call_args_list
    assert "reports/last_run.json" in args_list[0][0][0]
    # Check timestamp replacement of colons
    assert "reports/2024-01-01T12-00-00Z.json" in args_list[1][0][0]
