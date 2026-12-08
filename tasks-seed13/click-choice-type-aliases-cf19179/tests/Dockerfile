FROM python:3.12@sha256:c4aa5ba43fd26d3474002e6cac09b44e1ff61bd25429a727db81c2d3bd502bcd
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_INDEX=1 COLUMNS=80 TERM=dumb
# Pristine checkout of the recorded base commit (BuildKit fetches it; no network needed in RUN steps).
ADD --keep-git-dir=true https://github.com/pallets/click.git#cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 /app
ADD --checksum=sha256:711ffd45bf766d5264d487b917733b453d917afd2b0ad65223959f59089f875b https://files.pythonhosted.org/packages/3b/ab/b3226f0bd7cdcf710fbede2b3548584366da3b19b5021e74f5bde2a8fa3f/pytest-9.0.2-py3-none-any.whl /wheels/
ADD --checksum=sha256:f631c04d2c48c52b84d0d0549c99ff3859c98df65b3101406327ecc7d53fbf12 https://files.pythonhosted.org/packages/cb/b1/3846dd7f199d53cb17f49cba7e651e9ce294d8497c8c150530ed11865bb8/iniconfig-2.3.0-py3-none-any.whl /wheels/
ADD --checksum=sha256:e920276dd6813095e9377c0bc5566d94c932c33b27a3e3945d8389c374dd4746 https://files.pythonhosted.org/packages/54/20/4d324d65cc6d9205fabedc306948156824eb9f0ee1633355a8f7ec5c66bf/pluggy-1.6.0-py3-none-any.whl /wheels/
ADD --checksum=sha256:b36f1fef9334a5588b4166f8bcd26a14e521f2b55e6b9de3aaa80d3ff7a37529 https://files.pythonhosted.org/packages/b7/b9/c538f279a4e237a006a2c98387d081e9eb060d203d8ed34467cc0f0b9b53/packaging-26.0-py3-none-any.whl /wheels/
ADD --checksum=sha256:81a9e26dd42fd28a23a2d169d86d7ac03b46e2f8b59ed4698fb4785f946d0176 https://files.pythonhosted.org/packages/f4/7e/a72dd26f3b0f4f2bf1dd8923c85f7ceb43172af56d63c7383eb62b332364/pygments-2.20.0-py3-none-any.whl /wheels/
ADD --checksum=sha256:e7a0304069ea895172e3c7bb703292e992c5d1555dd1233ab7b5621b5b69e62c https://files.pythonhosted.org/packages/f2/65/b6ba90634c984a4fcc02c7e3afe523fef500c4980fec67cc27536ee50acf/flit_core-3.12.0-py3-none-any.whl /wheels/
WORKDIR /app
RUN git checkout -q --detach cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
 && pip install --no-cache-dir --find-links /wheels pytest==9.0.2 flit_core==3.12.0 \
 && pip install --no-cache-dir --no-deps --no-build-isolation -e /app \
 && useradd -m -u 1000 agent && chown -R agent:agent /app \
 && git config --system --add safe.directory /app
COPY . /tests/
