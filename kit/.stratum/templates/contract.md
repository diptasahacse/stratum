---
id: {{id}}
type: contract
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
provider: {{SVC-xxxx}}
consumers: []
interface_version: 1.0.0
breaking: false
spec: {{path to OpenAPI/AsyncAPI/proto, if any}}
summary: "{{the interface this component offers, in one line}}"
---

# {{title}}

<!-- An interface between components. A breaking change (breaking: true) needs approval by the owners of every consumer. -->

## Interface

{{Operations/events, request and response shapes, errors (or the spec file).}}

## Consumers

{{Who uses it and for what (SVC IDs).}}

## Versioning

{{How versions evolve; deprecation policy.}}

## Compatibility

{{What is backward compatible; what is breaking in this version.}}

## Contract tests
