"""
Vercel Serverless Function: Update CloudTouch Access
"""
import json
import os
import time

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

def save_cloudtouch_access(access_data):
    """Save CloudTouch access data to Redis"""
    if USE_REDIS:
        try:
            redis.set("cloudtouch_access", json.dumps(access_data))
            return True
        except:
            return False
    else:
        return False

def handler(req):
    """Vercel serverless function handler"""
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
        
        user_id = str(data.get('user_id', ''))
        action = data.get('action', '')
        
        access_data = load_cloudtouch_access()
        
        if action == "grant":
            if user_id not in access_data:
                access_data[user_id] = {
                    "granted_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "granted_by": "discord_bot",
                    "download_link": data.get("download_link", "")
                }
                save_cloudtouch_access(access_data)
                response = {"status": "granted"}
            else:
                response = {"status": "already_granted"}
        elif action == "revoke":
            if user_id in access_data:
                del access_data[user_id]
                save_cloudtouch_access(access_data)
                response = {"status": "revoked"}
            else:
                response = {"status": "not_found"}
        else:
            response = {"status": "no_change"}
        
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

