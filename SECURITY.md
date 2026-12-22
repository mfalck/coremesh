# Security policy

CoreMesh is used for sign-in, audit logs and HTTP hardening in other applications, so a flaw here is a
flaw in all of them.

## Supported versions

Fixes are made on `main` and released as a new patch version of the newest minor version.

## Reporting a vulnerability

Please do not open a public issue, pull request or discussion about a vulnerability. Report it through
the repository's **Security** tab, **Report a vulnerability**. Only the maintainers can see the report.

Include what an attacker can do and what they need first, the version, and the steps to reproduce it,
preferably as a small test. Use invented data only.

You should hear back within a week. A fix comes with a test that fails without it.

## What CoreMesh does not do

- It does not own users, roles or permissions: each application decides who may do what.
- It cannot make an application write a change and its audit entry in one transaction; it gives the
  application the means and a test for it.
- It reads no configuration and no environment variables: the application passes values in, and is
  responsible for keeping secrets out of its files and logs.
