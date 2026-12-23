# Verification image plus headless Chromium, for the browser check only.
ARG BASE=digger-verify
FROM ${BASE}
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
RUN pip install --no-cache-dir playwright==1.61.0 && playwright install --with-deps --only-shell chromium
