#!/bin/sh
set -e

echo "=========================================="
echo "Starting Environment Variable Replacement"
echo "=========================================="

# List semua environment variables yang akan di-replace
ENV_VARS="
REACT_APP_API_URL
REACT_APP_SSO_CREDENTIAL_URL
REACT_APP_SSO_API_URL
REACT_APP_SSO_LOGOUT_URL

REACT_APP_SSO_CLIENT_ID
REACT_APP_SSO_CLIENT_SECRET
REACT_APP_SSO_REDIRECT_URL      

REACT_APP_BACKEND_USERNAME
REACT_APP_BACKEND_PASSWORD
REACT_APP_API_URL
REACT_APP_API_GRAPH_URL
REACT_APP_API_KEY
"

# Counter untuk tracking
REPLACED_COUNT=0
FILE_COUNT=0

# Cari dan replace di semua file JS di folder assets
for file in /usr/share/nginx/html/static/js/*.js; do
  if [ -f "$file" ]; then
    FILE_COUNT=$((FILE_COUNT + 1))
    echo "Processing file: $(basename $file)"
    
    for var in $ENV_VARS; do
      # Ambil nilai dari environment variable
      value=$(eval echo \$$var)
      
      # Replace placeholder dengan nilai actual jika value tidak kosong
      if [ ! -z "$value" ]; then
        # Check apakah placeholder ada di file
        if grep -q "__${var}__" "$file"; then
          sed -i "s|__${var}__|${value}|g" "$file"
          REPLACED_COUNT=$((REPLACED_COUNT + 1))
          echo "  ✓ Replaced: $var"
        fi
      else
        echo "  ⚠ Warning: $var is empty or not set"
      fi
    done
    echo ""
  fi
done

echo "=========================================="
echo "Replacement Summary:"
echo "  Files processed: $FILE_COUNT"
echo "  Variables replaced: $REPLACED_COUNT"
echo "=========================================="
echo "Environment variables replacement completed!"
echo ""
