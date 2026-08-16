#!/usr/bin/env python3
"""
QuickKitAI CRM Sync Test - Tests full CRM read/write operations
Run after providing Twenty CRM API key
"""

import json
import os
import sys
import requests
from typing import Dict, Any

# Load CRM API key from vault
VAULT_PATH = "/opt/data/quickkitai_mvp/vault/credentials.json"

def load_crm_key() -> str:
    """Load CRM API key from vault"""
    try:
        with open(VAULT_PATH) as f:
            data = json.load(f)
        return data.get('crm', {}).get('api_key', '')
    except Exception as e:
        print(f"❌ Failed to load CRM key: {e}")
        return ''

def test_crm_read(base_url: str, headers: Dict[str, str]) -> Dict[str, Any]:
    """Test CRM read operations"""
    results = {}
    endpoints = [
        ('companies', '/rest/companies'),
        ('people', '/rest/people'),
        ('opportunities', '/rest/opportunities'),
        ('tasks', '/rest/tasks'),
    ]
    
    for name, endpoint in endpoints:
        try:
            resp = requests.get(f"{base_url}{endpoint}", headers=headers, timeout=15)
            results[name] = {
                'status': resp.status_code,
                'count': len(resp.json()) if resp.status_code == 200 and isinstance(resp.json(), list) else 'N/A',
                'ok': resp.status_code == 200
            }
            print(f"  {name}: {results[name]['status']} ({results[name]['count']} items)")
        except Exception as e:
            results[name] = {'status': 'error', 'error': str(e), 'ok': False}
            print(f"  {name}: ERROR - {e}")
    return results

def test_crm_write(base_url: str, headers: Dict[str, str]) -> Dict[str, Any]:
    """Test CRM write operations - CREATE"""
    results = {}
    
    # Test create company
    try:
        company_data = {
            "name": "QuickKitAI Test Company",
            "description": "Created by automated CRM sync test",
            "website": "https://quickkitai.com"
        }
        resp = requests.post(f"{base_url}/rest/companies", 
                           headers={**headers, 'Content-Type': 'application/json'},
                           json=company_data, timeout=15)
        results['create_company'] = {
            'status': resp.status_code,
            'ok': resp.status_code in [200, 201],
            'id': resp.json().get('id') if resp.status_code in [200, 201] else None
        }
        print(f"  create_company: {results['create_company']['status']} (ID: {results['create_company'].get('id')})")
    except Exception as e:
        results['create_company'] = {'status': 'error', 'error': str(e), 'ok': False}
        print(f"  create_company: ERROR - {e}")
    
    # Test create person/contact
    try:
        person_data = {
            "firstName": "Test",
            "lastName": "Contact",
            "email": "test-contact@quickkitai.com",
            "phone": "+1234567890"
        }
        resp = requests.post(f"{base_url}/rest/people",
                           headers={**headers, 'Content-Type': 'application/json'},
                           json=person_data, timeout=15)
        results['create_person'] = {
            'status': resp.status_code,
            'ok': resp.status_code in [200, 201],
            'id': resp.json().get('id') if resp.status_code in [200, 201] else None
        }
        print(f"  create_person: {results['create_person']['status']} (ID: {results['create_person'].get('id')})")
    except Exception as e:
        results['create_person'] = {'status': 'error', 'error': str(e), 'ok': False}
        print(f"  create_person: ERROR - {e}")
    
    return results

def test_dashboard_crm_endpoint(token: str) -> Dict[str, Any]:
    """Test dashboard's /api/crm proxy endpoint"""
    try:
        headers = {'Authorization': f'Bearer {token}'}
        resp = requests.get('https://dashboard.quickkitai.com/api/crm', headers=headers, timeout=15)
        data = resp.json() if resp.status_code == 200 else {}
        return {
            'status': resp.status_code,
            'ok': resp.status_code == 200,
            'has_companies': 'companies' in data,
            'has_contacts': 'contacts' in data,
            'has_deals': 'deals' in data,
            'data': data
        }
    except Exception as e:
        return {'status': 'error', 'error': str(e), 'ok': False}

def main():
    print("=" * 60)
    print("QuickKitAI CRM SYNC TEST")
    print("=" * 60)
    
    # Load API key
    api_key = load_crm_key()
    if not api_key or api_key == 'eyJhbG...VCJ9.eyJ......':
        print("❌ No valid CRM API key in vault")
        print("   Please generate one at https://crm.quickkitai.com")
        print("   Settings → API Keys → Create new")
        print("   Then update vault/credentials.json")
        return 1
    
    print(f"✅ CRM API key loaded: {api_key[:30]}...")
    
    # Get auth token from dashboard
    print("\n📡 Getting dashboard auth token...")
    try:
        login_resp = requests.post('https://dashboard.quickkitai.com/api/login',
                                   json={'username': 'Prince pinku', 'password': '8908444prince'},
                                   timeout=30)
    except requests.exceptions.Timeout:
        print("❌ Dashboard login timed out (30s)")
        return 1
    except Exception as e:
        print(f"❌ Dashboard login error: {e}")
        return 1
    
    token = login_resp.json().get('token')
    client_id = login_resp.json().get('client_id')
    print(f"✅ Dashboard token acquired (client: {client_id})")
    
    # Test Dashboard CRM proxy
    print("\n🔄 Testing Dashboard /api/crm proxy...")
    crm_result = test_dashboard_crm_endpoint(token)
    print(f"  Status: {crm_result['status']}")
    print(f"  Companies: {crm_result.get('has_companies')}")
    print(f"  Contacts: {crm_result.get('has_contacts')}")
    print(f"  Deals: {crm_result.get('has_deals')}")
    
    # Test direct Twenty CRM API
    print("\n🔄 Testing Direct Twenty CRM API...")
    base_url = "https://crm.quickkitai.com"
    headers = {'Authorization': f'Bearer {api_key}'}
    
    print("  READ operations:")
    read_results = test_crm_read(base_url, headers)
    
    print("  WRITE operations:")
    write_results = test_crm_write(base_url, headers)
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    all_read_ok = all(r.get('ok', False) for r in read_results.values())
    all_write_ok = all(r.get('ok', False) for r in write_results.values())
    proxy_ok = crm_result.get('ok', False)
    
    print(f"Dashboard CRM Proxy: {'✅ PASS' if proxy_ok else '❌ FAIL'}")
    print(f"Direct CRM READ:     {'✅ PASS' if all_read_ok else '❌ FAIL'}")
    print(f"Direct CRM WRITE:    {'✅ PASS' if all_write_ok else '❌ FAIL'}")
    
    if proxy_ok and all_read_ok and all_write_ok:
        print("\n🎉 ALL CRM TESTS PASSED!")
        return 0
    else:
        print("\n⚠️ Some tests failed - check output above")
        return 1

if __name__ == '__main__':
    sys.exit(main())