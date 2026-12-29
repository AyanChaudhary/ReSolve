#!/bin/sh
set -eu
# No registry credentials, daemon socket or source tree passed to the scanner.
scanner=aquasec/trivy@sha256:bcc376de8d77cfe086a917230e818dc9f8528e3c852f7b1aff648949b6258d1c
failed=0
for image in "${@:-}"; do
  test -n "$image" || { echo "Pass local image tags" >&2; exit 2; }
  docker image save "$image" | docker run --rm -i --entrypoint /bin/sh "$scanner" -ec '
    cat >/tmp/image.tar
    trivy image --input /tmp/image.tar --scanners vuln --severity HIGH,CRITICAL --no-progress --exit-code 1
  ' || failed=1
done
exit "$failed"
