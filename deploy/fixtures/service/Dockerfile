# Test service of pipeline-service-trunk and deploy-helm. Built and pushed by
# the tests, never pulled by the cluster (see helm/values.yaml).
FROM busybox:1.37 AS fixture
CMD ["sh", "-c", "echo fixture service; exec sleep 86400"]
