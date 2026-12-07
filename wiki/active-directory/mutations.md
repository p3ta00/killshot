# AD Mutations and Reset

Sensitive AD modules include:

- `ad-rbcd`: add or remove authorized RBCD delegation.
- `ad-shadow`: add a shadow credential and save generated material.
- `adcs-template`: save, write, or restore a certificate template.
- `kerberos-s4u`: request an S4U ticket with supplied service credentials.
- `whisker`: shadow-credential operations from a Windows foothold.
- `sharpgpoabuse`: modify a GPO where the identity has delegated rights.

Every mutation must record the original state and an inverse operation. A generated command is **Built**; it is not **Live-validated** until the intended directory change and reset are both observed.
