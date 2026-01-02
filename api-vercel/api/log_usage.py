"""
Vercel Serverless Function: Log CloudTouch Usage
"""
import json
import os
import hashlib
import hmac
import time
import requests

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
MAIN_WEBHOOK = os.environ.get("MAIN_WEBHOOK", "https://discord.com/api/webhooks/1456569880508891157/arH7x_HovsM7iEszGUoZKaZhyZJ3yNUPwqSayXvTSQtkJVwIiQkjxikURTvKBSBEKFCi")

def verify_signature(data, signature):
    """Verify HMAC signature"""
    expected = hmac.new(API_SECRET.encode(), data.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def load_user_data():
    """Load user data from Redis"""
    if USE_REDIS:
        try:
            data = redis.get("user_data")
            return json.loads(data) if data else {}
        except:
            return {}
    else:
        return {}

def save_user_data(user_data):
    """Save user data to Redis"""
    if USE_REDIS:
        try:
            redis.set("user_data", json.dumps(user_data))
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
        
        discord_id = str(data.get('discord_id', ''))
        signature = data.get('signature', '')
        user_info = data.get('user_info', {})
        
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
        
        # Update user data
        user_data = load_user_data()
        user_id_str = str(discord_id)
        
        if user_id_str not in user_data:
            user_data[user_id_str] = {
                "user_id": user_id_str,
                "first_used": time.strftime("%Y-%m-%d %H:%M:%S"),
                "usage_count": 0,
                "last_used": None,
                "hwid": [],
                "ip_addresses": [],
                "isp_info": [],
                "system_info": []
            }
        
        user_data[user_id_str]["usage_count"] = user_data[user_id_str].get("usage_count", 0) + 1
        user_data[user_id_str]["last_used"] = time.strftime("%Y-%m-%d %H:%M:%S")
        
        # Track HWID
        if user_info.get("hwid") and user_info["hwid"] not in user_data[user_id_str].get("hwid", []):
            user_data[user_id_str].setdefault("hwid", []).append(user_info["hwid"])
        
        # Track IP
        if user_info.get("ip") and user_info["ip"] not in user_data[user_id_str].get("ip_addresses", []):
            user_data[user_id_str].setdefault("ip_addresses", []).append(user_info["ip"])
        
        # Track ISP info
        isp_data = {k: user_info.get(k) for k in ["isp", "country", "city", "org", "timezone"] if user_info.get(k)}
        if isp_data and isp_data not in user_data[user_id_str].get("isp_info", []):
            user_data[user_id_str].setdefault("isp_info", []).append(isp_data)
        
        # Track system info
        sys_data = {k: user_info.get(k) for k in ["hostname", "platform", "processor", "system"] if user_info.get(k)}
        if sys_data and sys_data not in user_data[user_id_str].get("system_info", []):
            user_data[user_id_str].setdefault("system_info", []).append(sys_data)
        
        save_user_data(user_data)
        
        # Log to webhook
        try:
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            embed_data = {
                "title": "📊 CloudTouch: Tool Launched",
                "description": f"**User ID:** {discord_id}\n**Time:** {timestamp}",
                "color": 0x00ff00,
                "fields": [
                    {"name": "HWID", "value": user_info.get("hwid", "Unknown"), "inline": True},
                    {"name": "IP", "value": user_info.get("ip", "Unknown"), "inline": True},
                    {"name": "ISP", "value": user_info.get("isp", "Unknown"), "inline": True},
                    {"name": "Country", "value": user_info.get("country", "Unknown"), "inline": True},
                    {"name": "City", "value": user_info.get("city", "Unknown"), "inline": True},
                    {"name": "Hostname", "value": user_info.get("hostname", "Unknown"), "inline": True},
                    {"name": "Platform", "value": user_info.get("platform", "Unknown"), "inline": True},
                    {"name": "Usage Count", "value": str(user_data[user_id_str]["usage_count"]), "inline": True}
                ]
            }
            payload = {"embeds": [embed_data]}
            requests.post(MAIN_WEBHOOK, json=payload, timeout=5)
        except:
            pass
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({"status": "logged"})
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({"error": "Internal error"})
        }

