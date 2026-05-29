-- SPDX-License-Identifier: Apache-2.0
-- Create the wardsim database for sim-engine meta-state persistence.
-- The hapi database is created automatically by the POSTGRES_DB env var;
-- this init script runs once on first container start to add the second DB.
CREATE DATABASE wardsim;
