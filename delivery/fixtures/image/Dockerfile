# Test image of delivery/docker-test and pipeline-docker-artifact-trunk.
FROM busybox:1.37 AS healthy
RUN mkdir /www && echo ok > /www/index.html
CMD ["httpd", "-f", "-p", "8080", "-h", "/www"]

# Builds, then stops one second after its start.
FROM healthy AS broken
CMD ["sh", "-c", "echo broken image; sleep 1; exit 3"]
