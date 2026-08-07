from functools import wraps
import re

# PII field registry
PII_FIELDS = {'email', 'phone', 'device_fp', 'ip_address', 'buyer_id', 'seller_id', 'name', 'address'}

def tag_pii(data: dict) -> dict:
    """Returns dict with PII fields marked with __pii__ suffix in keys for audit"""
    result = {}
    for k, v in data.items():
        if isinstance(v, dict):
            result[f"{k}__pii__" if k in PII_FIELDS else k] = tag_pii(v)
        else:
            result[f"{k}__pii__" if k in PII_FIELDS else k] = v
    return result

def mask_pii(data: dict) -> dict:
    """Returns dict with PII values masked (first 3 chars + ***** + last 2 chars)"""
    result = {}
    for k, v in data.items():
        if isinstance(v, dict):
            result[k] = mask_pii(v)
        elif k in PII_FIELDS and isinstance(v, str):
            if len(v) <= 5:
                result[k] = "*****"
            else:
                result[k] = f"{v[:3]}*****{v[-2:]}"
        else:
            result[k] = v
    return result

def extract_pii_fields(data: dict) -> dict:
    """Returns only the PII fields from a dict"""
    result = {}
    for k, v in data.items():
        if k in PII_FIELDS:
            result[k] = v
        elif isinstance(v, dict):
            nested = extract_pii_fields(v)
            if nested:
                result[k] = nested
    return result
