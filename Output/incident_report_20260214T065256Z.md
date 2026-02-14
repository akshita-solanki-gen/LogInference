# Incident Report Summary

## Overview

**Root Cause System:** Inventory Database
**Source Category:** inventory-db
**Root Cause Event Index:** 19
**Confidence:** 0.9
**Recommended Owner Team:** Inventory Database

## Incident Details

**Summary:** A database deadlock in the Inventory Database occurred while attempting to lock inventory rows during checkout. The deadlock persisted through a retry attempt, causing the inventory reservation to fail completely.

**User Impact:** The user's checkout process for order_id=50001 failed with a HTTP 500 error. The order was not placed and no payment was processed due to the inventory reservation failure.

**Fix Direction:** Investigate concurrent transaction patterns in the inventory database that are causing deadlocks on SKU-XYZ-L. Consider reviewing the database's lock escalation settings or optimizing the SELECT FOR UPDATE query pattern.

## Root Cause Log Excerpt

```
Deadlock detected while locking row for sku=SKU-XYZ-L; transaction aborted
```

## Timeline

**[17]** `2025-06-01T14:20:00.070Z` - **Inventory Service** (inventory-service) - WARN - *propagation*
  - Cache miss for SKU-XYZ-L triggered a database lookup

**[18]** `2025-06-01T14:20:00.074Z` - **Inventory Database** (inventory-db) - INFO - *propagation*
  - Database attempting to lock inventory rows for update

**[19]** `2025-06-01T14:20:00.080Z` - **Inventory Database** (inventory-db) - ERROR - *root_cause*
  - Database deadlock detected while trying to lock row for SKU-XYZ-L

**[20]** `2025-06-01T14:20:00.084Z` - **Inventory Service** (inventory-service) - ERROR - *propagation*
  - Inventory Service received deadlock error from database

**[23]** `2025-06-01T14:20:00.101Z` - **Inventory Database** (inventory-db) - ERROR - *propagation*
  - Second deadlock occurred during retry attempt

**[25]** `2025-06-01T14:20:00.110Z` - **Inventory Service** (inventory-service) - ERROR - *propagation*
  - Inventory Service gave up after retry failure

**[31]** `2025-06-01T14:20:00.134Z` - **API Gateway** (api-gateway) - ERROR - *propagation*
  - Final error returned to user as HTTP 500

## Reasoning

The earliest error in the sequence is a database deadlock in inventory-db at index 19. This is a clear internal database failure, not a downstream dependency issue. The error persisted through a retry attempt with the same SKU, indicating a systemic issue with how the database handles concurrent inventory locks. All subsequent errors are propagations of this initial failure through the service chain.
