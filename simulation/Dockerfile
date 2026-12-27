# LinuxCNC with the simulated OpenATC machine, shown in the browser. Works on amd64 and arm64 (Apple Silicon).
# Built from the root of the repository: see compose.yaml
FROM ubuntu:26.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      linuxcnc-uspace python3-opengl python3-tk libgl1-mesa-dri fonts-dejavu-core \
      tigervnc-standalone-server openbox novnc websockify && rm -rf /var/lib/apt/lists/*
# Simulation only, no real time: without setuid, everything shares the memory of the same user
RUN chmod u-s /usr/bin/rtapi_app && useradd -m -s /bin/bash cnc
COPY --chown=cnc docs/viewer/parts.json /home/cnc/OpenATC/docs/viewer/parts.json
COPY --chown=cnc cnc-config/linuxcnc/openatc_change.ngc /home/cnc/OpenATC/cnc-config/linuxcnc/openatc_change.ngc
COPY --chown=cnc simulation /home/cnc/OpenATC/simulation
USER cnc
WORKDIR /home/cnc/OpenATC/simulation
EXPOSE 6080
CMD ["./docker/start.sh"]
