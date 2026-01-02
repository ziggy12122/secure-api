"""
Vercel Serverless Function: Check CloudTouch Access
"""
import json
import os
import hashlib
import hmac

# Use Upstash Redis for data storage
try:
    from upstash_redis import Redis
    redis_url = os.environ.get("UPSTASH_REDIS_REST_URL")
    redis_token = os.environ.get("UPSTASH_REDIS_REST_TOKEN")
    if redis_url and redis_token:
        redis = Redis(url=redis_url, token=redis_token)
        USE_REDIS = True
    else:
        USE_REDIS = False
except:
    USE_REDIS = False

API_SECRET = os.environ.get("CLOUDTOUCH_API_SECRET", "CLOUDTOUCH_SECRET_KEY")

def verify_signature(data, signature):
    """Verify HMAC signature"""
    expected = hmac.new(API_SECRET.encode(), data.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def load_cloudtouch_access():
    """Load CloudTouch access data from Redis"""
    if USE_REDIS:
        try:
            data = redis.get("cloudtouch_access")
            return json.loads(data) if data else {}
        except:
            return {}
    else:
        return {}

def handler(req):
    """Vercel serverless function handler"""
    # Handle CORS
    if req.method == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "POST, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type"
            }
        }
    
    if req.method != "POST":
        return {
            "statusCode": 405,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({"error": "Method not allowed"})
        }
    
    try:
        # Get request body
        body = req.body
        if isinstance(body, str):
            data = json.loads(body)
        elif isinstance(body, bytes):
            data = json.loads(body.decode('utf-8'))
        else:
            data = body if body else {}
        
        discord_id = str(data.get('discord_id', ''))
        signature = data.get('signature', '')
        
        # Verify signature
        if not verify_signature(discord_id, signature):
            return {
                "statusCode": 403,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*"
                },
                "body": json.dumps({"error": "Invalid signature"})
            }
        
        access_data = load_cloudtouch_access()
        has_access = discord_id in access_data
        
        if has_access:
            response = {
                "access": True,
                "granted_at": access_data[discord_id].get("granted_at", "Unknown")
            }
        else:
            response = {
                "access": False,
                "message": "Access denied. Purchase access using /cloudtouch-payment in Discord."
            }
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps(response)
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({"error": str(e)})
        }

