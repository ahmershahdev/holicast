FROM mcr.microsoft.com/playwright:v1.66.0-noble@sha256:34fd38488e4367bb217f88795119f8f07eb2822ee8684d7f24d3430945319bbe
WORKDIR /audit
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts
COPY server.mjs client.mjs tests/browser/
RUN mkdir /audit/tls && chown pwuser:pwuser /audit/tls
USER pwuser
