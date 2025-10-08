print("Python is working!")
print("Let's test basic imports...")

try:
    import flask
    print("✓ Flask imported successfully")
except ImportError as e:
    print(f"✗ Flask import failed: {e}")

try:
    import requests
    print("✓ Requests imported successfully") 
except ImportError as e:
    print(f"✗ Requests import failed: {e}")

print("Test complete!")
