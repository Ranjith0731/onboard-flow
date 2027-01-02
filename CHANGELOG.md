# Changelog

## Unreleased

### Added
- Change your password, or reset a forgotten one with a one-time code from an administrator
- CI job that runs the checks and starts the API on Windows, with Python 3.12 and Node 26
- `WEB_PORT` setting for computers where port 8080 is not available, and Windows tips in the README

### Fixed
- A restart no longer resets a changed demo account password

### Removed
- The generated `.coverage` file, which was committed by mistake

## 0.2.0 - 2027-01-02

### Added
- Layered backend with interfaces between the layers, and a React and TypeScript web app
- A queue for work that waits for a person, safe against two people deciding at once
- Sign-in with roles
- Type checks, a coverage gate and Docker Compose
- Requirements, architecture and contribution documents

## 0.1.0 - 2027-01-02

- First working version of OnboardFlow
