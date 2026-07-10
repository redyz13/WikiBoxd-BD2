# WikiBoxd — Theoretical Notes

This document briefly discusses BASE and CAP in relation to WikiBoxd.

## BASE Properties

WikiBoxd runs on a local single-node MongoDB instance, so BASE properties are mostly discussed at a theoretical level rather than implemented through a distributed architecture.

## Basically Available

WikiBoxd does not implement high availability because it uses one local MongoDB node. The application is available as long as the Docker Compose environment and MongoDB container are running.

## Soft State

WikiBoxd does not use replication or background synchronization. However, some values are computed dynamically from the current database state, such as movie review counts, average ratings and list contents.

## Eventual Consistency

WikiBoxd does not use replicas, so eventual consistency between nodes is not part of the actual deployment. Reads and writes happen on the same MongoDB node.

## CAP in WikiBoxd

WikiBoxd uses a local single-node MongoDB setup. Therefore, real CAP trade-offs are outside the practical scope of the implementation.

The project prioritizes local consistency, simplicity and reproducibility. It does not provide partition tolerance, sharding, replica failover or distributed availability.
