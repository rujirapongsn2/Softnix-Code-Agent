#!/usr/bin/env python3
"""Test script to understand Softnix API behavior."""

import asyncio
import httpx


async def test_softnix_models_api(api_key: str) -> None:
    """Test the Softnix models endpoint."""
    
    base_url = "https://genai.softnix.ai/external/openai"
    endpoint = f"{base_url}/models"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    
    print(f"Testing Softnix API...")
    print(f"Endpoint: {endpoint}")
    print(f"Method: POST")
    print(f"Headers: {headers}")
    print("-" * 50)
    
    async with httpx.AsyncClient(timeout=15.0) as client:
        # Test POST method
        print("\n1. Testing POST /models...")
        try:
            response = await client.post(endpoint, headers=headers)
            print(f"   Status: {response.status_code}")
            print(f"   Response: {response.text[:500] if response.text else 'Empty'}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"   JSON type: {type(data)}")
                if isinstance(data, dict):
                    print(f"   Keys: {data.keys()}")
                    if "data" in data:
                        models = data["data"]
                        print(f"   Models count: {len(models)}")
                        for i, model in enumerate(models[:5]):
                            print(f"   - {model.get('id', model)}")
                elif isinstance(data, list):
                    print(f"   List count: {len(data)}")
                    for i, item in enumerate(data[:5]):
                        print(f"   - {item}")
        except Exception as e:
            print(f"   Error: {e}")
        
        # Test GET method for comparison
        print("\n2. Testing GET /models...")
        try:
            response = await client.get(endpoint, headers=headers)
            print(f"   Status: {response.status_code}")
            print(f"   Response: {response.text[:500] if response.text else 'Empty'}")
        except Exception as e:
            print(f"   Error: {e}")


async def test_openai_models_api(api_key: str) -> None:
    """Test the OpenAI models endpoint for comparison."""
    
    base_url = "https://api.openai.com/v1"
    endpoint = f"{base_url}/models"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    
    print(f"\nTesting OpenAI API...")
    print(f"Endpoint: {endpoint}")
    print(f"Method: GET")
    print("-" * 50)
    
    async with httpx.AsyncClient(timeout=15.0) as client:
        print("\n1. Testing GET /models...")
        try:
            response = await client.get(endpoint, headers=headers)
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"   JSON type: {type(data)}")
                if isinstance(data, dict):
                    print(f"   Keys: {data.keys()}")
                    if "data" in data:
                        models = data["data"]
                        print(f"   Models count: {len(models)}")
                        for i, model in enumerate(models[:5]):
                            print(f"   - {model.get('id', model)}")
            else:
                print(f"   Response: {response.text[:200]}")
        except Exception as e:
            print(f"   Error: {e}")


if __name__ == "__main__":
    import os
    import sys
    
    print("=" * 60)
    print("Softnix & OpenAI API Test")
    print("=" * 60)
    
    # Get API key from command line, env var, or prompt
    softnix_key = None
    if len(sys.argv) >= 2:
        softnix_key = sys.argv[1]
    else:
        softnix_key = os.environ.get("SOFTNIX_API_KEY", "")
    
    if not softnix_key:
        print("Usage: python test_softnix_api.py <SOFTNIX_API_KEY> [OPENAI_API_KEY]")
        print("Or set SOFTNIX_API_KEY environment variable")
        sys.exit(1)
    
    asyncio.run(test_softnix_models_api(softnix_key))
    
    print("\n")
    
    # Optionally test OpenAI
    openai_key = None
    if len(sys.argv) >= 3:
        openai_key = sys.argv[2]
    else:
        openai_key = os.environ.get("OPENAI_API_KEY", "")
    
    if openai_key:
        asyncio.run(test_openai_models_api(openai_key))
