# System Documentation

This document contains embedded Mermaid diagrams alongside standard code blocks.

## Request Flow

```mermaid
flowchart LR
    User([User]) --> API[API Server]
    API --> DB[(Database)]
```

Regular code blocks must remain untouched:

```sh
bmmdc -i docs.md -o docs.out.md -e svg
```

## Authentication Sequence

```mermaid
sequenceDiagram
    Client->>Auth: Request token
    Auth-->>Client: JWT
```

Done!
