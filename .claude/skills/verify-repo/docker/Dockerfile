# Verification image: the pinned app image plus coverage and complexity tools.
# When the app moves to a newer Python/Django, rebuild with: docker build --build-arg BASE=<new app image> ...
ARG BASE=digger-web
FROM ${BASE}
RUN pip install --no-cache-dir mutmut==3.10.0
RUN pip install --no-cache-dir pytest-cov==4.1.0 coverage==7.2.7 radon==6.0.1
# mutmut 3 needs a newer coverage than the CRAP baseline was recorded with; mutation.sh puts this copy first on PYTHONPATH.
RUN pip install --no-cache-dir --target /opt/mutmut-coverage coverage==7.18.0
