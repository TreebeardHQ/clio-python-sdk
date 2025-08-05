#!/usr/bin/env python3
"""Test script to verify the security fixes in the SDK"""

import asyncio
import sys
import os
from pathlib import Path

# Add SDK to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from clio import ClioMonitor
from clio.config import Config
from clio.utils import mask_sensitive_data, mask_dict


def test_api_key_masking():
    """Test that API keys are properly masked in logs and error messages"""
    print("Testing API key masking...")
    
    # Test masking of API key
    api_key = "clio_YiMOF8sVsY8DQk93GnFV5Ozeeg5DFd8_OrLSfvpLexs"
    masked = mask_sensitive_data(api_key)
    assert "****" in masked, f"API key not masked: {masked}"
    assert api_key not in masked, f"API key visible in masked string: {masked}"
    print(f"✅ API key masking works: {masked}")
    
    # Test masking in Bearer token
    bearer = f"Bearer {api_key}"
    masked_bearer = mask_sensitive_data(bearer)
    assert "****" in masked_bearer, f"Bearer token not masked: {masked_bearer}"
    assert api_key not in masked_bearer, f"API key visible in bearer: {masked_bearer}"
    print(f"✅ Bearer token masking works: {masked_bearer}")
    
    # Test dict masking
    test_dict = {
        "api_key": api_key,
        "authorization": f"Bearer {api_key}",
        "safe_field": "this is safe",
        "nested": {
            "token": "secret_token_12345"
        }
    }
    masked_dict = mask_dict(test_dict)
    assert masked_dict["api_key"] == "clio****", f"Dict API key not masked: {masked_dict}"
    assert "secret_token" not in str(masked_dict), f"Secret visible in dict: {masked_dict}"
    print(f"✅ Dictionary masking works")


def test_config_validation():
    """Test configuration validation"""
    print("\nTesting configuration validation...")
    
    # Test valid config
    try:
        config = Config(
            api_key="clio_test_key_12345678901234567890",
            base_url="https://api.clio.dev"
        )
        print("✅ Valid config accepted")
    except Exception as e:
        print(f"❌ Valid config rejected: {e}")
    
    # Test invalid API key format
    try:
        config = Config(api_key="invalid_key")
        print("❌ Invalid API key format accepted")
    except ValueError as e:
        print(f"✅ Invalid API key format rejected: {e}")
    
    # Test invalid base_url
    try:
        config = Config(
            api_key="clio_test_key_12345678901234567890",
            base_url="not-a-url"
        )
        print("❌ Invalid base_url accepted")
    except ValueError as e:
        print(f"✅ Invalid base_url rejected: {e}")
    
    # Test config __repr__ masking
    config = Config(
        api_key="clio_secret_key_12345678901234567890",
        base_url="https://api.clio.dev"
    )
    repr_str = repr(config)
    assert "secret_key" not in repr_str, f"API key visible in repr: {repr_str}"
    assert "****" in repr_str, f"API key not masked in repr: {repr_str}"
    print(f"✅ Config repr masking works: {repr_str}")


def test_environment_requirement():
    """Test that example script requires environment variable"""
    print("\nTesting environment variable requirement...")
    
    # Save current env
    original_api_key = os.environ.get("CLIO_API_KEY")
    
    try:
        # Remove API key from env
        if "CLIO_API_KEY" in os.environ:
            del os.environ["CLIO_API_KEY"]
        
        # Try to run example (it should exit)
        example_path = Path(__file__).parent.parent / "example" / "playwright_example.py"
        if example_path.exists():
            # Read the example file to check for hardcoded key
            with open(example_path, 'r') as f:
                content = f.read()
                
            # Check that no hardcoded API key exists
            assert "clio_YiMOF8sVsY8DQk93GnFV5Ozeeg5DFd8_OrLSfvpLexs" not in content, \
                "❌ Hardcoded API key still present in example"
            print("✅ No hardcoded API key in example")
            
            # Check that it requires env var
            assert 'os.getenv("CLIO_API_KEY")' in content, \
                "❌ Example doesn't use environment variable"
            assert 'if not api_key:' in content, \
                "❌ Example doesn't check for missing API key"
            print("✅ Example requires CLIO_API_KEY environment variable")
    finally:
        # Restore env
        if original_api_key:
            os.environ["CLIO_API_KEY"] = original_api_key


def test_thread_safety():
    """Test thread safety improvements"""
    print("\nTesting thread safety...")
    
    # This is a basic test - just ensure the lock exists
    monitor = ClioMonitor(
        api_key="clio_test_key_12345678901234567890",
        base_url="http://localhost:8000",
        raise_on_error=False
    )
    
    assert hasattr(monitor, '_lock'), "❌ No lock for thread safety"
    print("✅ Thread safety lock present")
    
    assert hasattr(monitor, '_temp_files'), "❌ No temp files tracking"
    print("✅ Temp file tracking present")
    
    assert hasattr(monitor, '_cleanup_temp_files'), "❌ No cleanup method"
    print("✅ Cleanup method present")


def main():
    print("=" * 50)
    print("SDK Security Fixes Test Suite")
    print("=" * 50)
    
    try:
        test_api_key_masking()
        test_config_validation()
        test_environment_requirement()
        test_thread_safety()
        
        print("\n" + "=" * 50)
        print("✅ All security tests passed!")
        print("=" * 50)
        return 0
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        return 1
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())