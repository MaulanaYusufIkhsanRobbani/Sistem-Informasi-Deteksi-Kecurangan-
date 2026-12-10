FROM node:22-alpine AS build

# Set working directory
WORKDIR /app

# Copy dependency files
COPY package.json package-lock.json ./

# Configure npm retry
RUN npm config set fetch-retries 5 \
    && npm config set fetch-retry-mintimeout 20000 \
    && npm config set fetch-retry-maxtimeout 120000 \
    && npm config set fetch-timeout 300000

# Install dependencies
RUN npm ci --no-audit --no-fund

# Copy source code
COPY . .

# Set environment variables
ENV REACT_APP_SSO_API_URL=__REACT_APP_SSO_API_URL__
ENV REACT_APP_SSO_REDIRECT_URL=__REACT_APP_SSO_REDIRECT_URL__
ENV REACT_APP_SSO_LOGOUT_URL=__REACT_APP_SSO_LOGOUT_URL__
ENV REACT_APP_SSO_LOGOUT_URL=__REACT_APP_SSO_LOGOUT_URL__
ENV REACT_APP_SSO_RESET_PASSWORD_URL=__REACT_APP_SSO_RESET_PASSWORD_URL__


ENV REACT_APP_SSO_CLIENT_ID=__REACT_APP_SSO_CLIENT_ID__
ENV REACT_APP_SSO_CLIENT_SECRET=__REACT_APP_SSO_CLIENT_SECRET__
ENV REACT_APP_SSO_CREDENTIAL_URL=__REACT_APP_SSO_CREDENTIAL_URL__


ENV REACT_APP_BACKEND_USERNAME=__REACT_APP_BACKEND_USERNAME__
ENV REACT_APP_BACKEND_PASSWORD=__REACT_APP_BACKEND_PASSWORD__
ENV REACT_APP_API_URL=__REACT_APP_API_URL__
ENV REACT_APP_API_GRAPH_URL=__REACT_APP_API_GRAPH_URL__
ENV REACT_APP_API_KEY=__REACT_APP_API_KEY__

RUN npm cache clean --force
RUN rm -rf build

RUN npm run build

# Production stage
FROM nginx:alpine

# Create nginx cache directories in /tmp for OpenShift read-only filesystem
RUN mkdir -p /tmp/nginx/cache/client_temp \
    /tmp/nginx/cache/proxy_temp \
    /tmp/nginx/cache/fastcgi_temp \
    /tmp/nginx/cache/uwsgi_temp \
    /tmp/nginx/cache/scgi_temp \
    && chown -R nginx:nginx /tmp/nginx \
    && chmod -R 755 /tmp/nginx

# Copy built application
COPY --from=build /app/build /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Create custom nginx.conf for OpenShift compatibility
RUN echo 'worker_processes auto;' > /etc/nginx/nginx.conf && \
    echo 'error_log /dev/stderr;' >> /etc/nginx/nginx.conf && \
    echo 'pid /dev/null;' >> /etc/nginx/nginx.conf && \
    echo '' >> /etc/nginx/nginx.conf && \
    echo 'events {' >> /etc/nginx/nginx.conf && \
    echo '    worker_connections 1024;' >> /etc/nginx/nginx.conf && \
    echo '}' >> /etc/nginx/nginx.conf && \
    echo '' >> /etc/nginx/nginx.conf && \
    echo 'http {' >> /etc/nginx/nginx.conf && \
    echo '    include /etc/nginx/mime.types;' >> /etc/nginx/nginx.conf && \
    echo '    default_type application/octet-stream;' >> /etc/nginx/nginx.conf && \
    echo '    access_log /dev/stdout;' >> /etc/nginx/nginx.conf && \
    echo '    include /etc/nginx/conf.d/*.conf;' >> /etc/nginx/nginx.conf && \
    echo '}' >> /etc/nginx/nginx.conf

# Copy script untuk replace environment variables
COPY env_configuration.sh /docker-entrypoint.d/40-env_configuration.sh
RUN chmod +x /docker-entrypoint.d/40-env_configuration.sh


# Expose port
EXPOSE 3000

# Start nginx
CMD ["nginx", "-c", "/etc/nginx/nginx.conf", "-g", "daemon off;"]
