# Incident Report Summary

## Overview

**Root Cause System:** Inventory Database
**Source Category:** inventory-db
**Root Cause Event Index:** 19
**Confidence:** 0.92
**Recommended Owner Team:** Inventory Database

## Incident Details

**Summary:** A deadlock in the Inventory Database prevented stock reservation, causing the checkout flow to fail and the client to receive a 500 error.

**User Impact:** The user's checkout request returned an HTTP 500 response and no order was created.

**Fix Direction:** Investigate deadlock conditions in the Inventory Database (e.g., row locking order, transaction isolation) and add retry/back‑off logic to reduce contention.

## Root Cause Log Excerpt

```
Deadlock detected while locking row for sku=SKU-XYZ-L; transaction aborted
```

## Secondary Candidate Systems

### Inventory Service
- **Source Category:** inventory-service
- **Confidence:** 0.6
- **Reason:** Failed to reserve stock due to DBDeadlock from inventory-db and later gave up, propagating the error upstream

## Timeline

**[15]** `2025-06-01T14:20:00.062Z` - **Inventory Service** (inventory-service) - INFO - *noise*
  - ReserveStock called for 2 items

**[17]** `2025-06-01T14:20:00.070Z` - **Inventory Service** (inventory-service) - WARN - *noise*
  - Cache miss for SKU-XYZ-L, will query DB

**[18]** `2025-06-01T14:20:00.074Z` - **Inventory Database** (inventory-db) - INFO - *noise*
  - Executing SELECT ... FOR UPDATE on inventory rows

**[19]** `2025-06-01T14:20:00.080Z` - **Inventory Database** (inventory-db) - ERROR - *root_cause*
  - Deadlock detected while locking row for SKU-XYZ-L

**[20]** `2025-06-01T14:20:00.084Z` - **Inventory Service** (inventory-service) - ERROR - *propagation*
  - Failed to reserve stock due to DBDeadlock from inventory-db

**[21]** `2025-06-01T14:20:00.088Z` - **Inventory Service** (inventory-service) - WARN - *propagation*
  - Scheduling reserveStock retry attempt=1

**[23]** `2025-06-01T14:20:00.101Z` - **Inventory Database** (inventory-db) - ERROR - *propagation*
  - Deadlock detected again on SKU-XYZ-L during retry

**[24]** `2025-06-01T14:20:00.106Z` - **Inventory Service** (inventory-service) - ERROR - *propagation*
  - ReserveStock retry attempt=1 failed with DBDeadlock

**[25]** `2025-06-01T14:20:00.110Z` - **Inventory Service** (inventory-service) - ERROR - *propagation*
  - Giving up on reserveStock, returning HTTP 500 to checkout-service

**[26]** `2025-06-01T14:20:00.114Z` - **Checkout Service** (checkout-service) - ERROR - *propagation*
  - Inventory reservation failed: downstream inventory-service HTTP 500

**[29]** `2025-06-01T14:20:00.126Z` - **Checkout Service** (checkout-service) - ERROR - *propagation*
  - Checkout failed, returning 502 Bad Gateway to api-gateway

**[31]** `2025-06-01T14:20:00.134Z` - **API Gateway** (api-gateway) - ERROR - *propagation*
  - Sending HTTP 500 to client for POST /checkout

## Reasoning

The earliest error is a DBDeadlock in inventory-db (index 19), which is an internal failure. Subsequent errors in inventory-service, checkout-service, and api-gateway are downstream effects that propagate the DB failure. No earlier internal errors appear, so inventory-db is the root cause.
