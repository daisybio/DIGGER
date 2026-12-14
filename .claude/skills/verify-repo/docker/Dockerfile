# Verification image: the pinned app image plus coverage and complexity tools.
# When the app moves to a newer Python/Django, rebuild with: docker build --build-arg BASE=<new app image> ...
ARG BASE=digger-web
FROM ${BASE}
RUN pip install --no-cache-dir pytest-cov==4.1.0 coverage==7.2.7 radon==6.0.1
RUN pip install --no-cache-dir mutmut==3.10.0
