#!/bin/bash

GATEWAY="http://localhost:8000"

echo "=== Health Check ==="
curl -s $GATEWAY/health | jq

echo -e "\n=== Login ==="
TOKEN=$(curl -s -X POST $GATEWAY/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"user1","password":"pass123"}' | jq -r '.access_token')
echo "Token: ${TOKEN:0:50}..."

echo -e "\n=== Get Products ==="
curl -s $GATEWAY/api/v1/products -H "Authorization: Bearer $TOKEN" | jq

echo -e "\n=== Get Orders ==="
curl -s $GATEWAY/api/v1/orders -H "Authorization: Bearer $TOKEN" | jq

echo -e "\n=== Create Order ==="
curl -s -X POST $GATEWAY/api/v1/orders \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"product_id":1,"quantity":2}' | jq

echo -e "\n=== Rate Limit Test (10 quick requests) ==="
for i in {1..10}; do
  STATUS=$(curl -s -o /dev/null -w "%{http_code}" $GATEWAY/health)
  echo "Request $i: $STATUS"
done