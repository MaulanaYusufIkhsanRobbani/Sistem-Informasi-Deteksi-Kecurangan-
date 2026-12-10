#!/bin/bash
set -x

npm cache clean --force
rm -rf node_modules build dist .next .nuxt
npm install
npm run build
