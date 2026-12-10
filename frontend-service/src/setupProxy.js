const { createProxyMiddleware } = require('http-proxy-middleware');

module.exports = function (app) {
    app.use(
        createProxyMiddleware({
            target: process.env.REACT_APP_API_GRAPH_URL,
            changeOrigin: true,
            pathFilter: '/get_network_graph',
        })
    );
};
