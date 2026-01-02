"""
Vercel Serverless Function: Health Check
"""
import json

def handler(req):
    """Vercel serverless function handler"""
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps({"status": "online"})
    }

