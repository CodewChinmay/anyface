# Security policy

## Reporting a vulnerability

Please **do not open a public issue** for security problems.

Report it privately through GitHub instead: open the repository's **Security** tab and choose **Report a vulnerability**. You'll get a reply within a week. If the report is confirmed, a fix is released and you're credited, unless you'd rather not be.

## What anyface protects against

anyface is built for running your own functions on your own machine. By default:

- **Servers listen on `127.0.0.1` only**, so other machines can't reach them.
- **Requests must be addressed to localhost.** A request with any other `Host` header is rejected, which blocks DNS-rebinding attacks from malicious websites.
- **Other websites can't run your functions.** A cross-site `POST` to the web form or the REST API is refused with `403` before the function runs, unless its origin is named with `--cors-origin`.
- **Uploads are kept in a private temporary folder.** Filenames are reduced to one safe part, so an upload can't be written outside that folder. Files are deleted with the run they belong to.
- **Callers on a public address can't name files on the server** for `Path` parameters. They upload the file instead, unless you pass `--allow-server-paths`.
- **Request size is limited** to 200 MB, uploads go straight to disk, and at most 64 functions run at once. `--max-upload-mb`, `--max-runs` and `--timeout` change these limits.
- **Only the functions you register are served**, and `interfaces=` limits where each one appears.
- **Returned files are always sent as downloads**, never rendered as pages, and every response carries `nosniff`, `X-Frame-Options: DENY` and a strict Content Security Policy.
- **All text is HTML-escaped** before it's shown in the page.
- **Download links use random, unguessable tokens**, and only files your function returned can be downloaded.

## What you are responsible for

- **Login is opt-in.** If you start a server with `--host 0.0.0.0` (or any non-local address) without `--token-env`, anyone who can reach that address can run your functions, and anyface prints a warning. With `--token-env`, the web form asks for the token and the REST API wants `Authorization: Bearer <token>`.
- **anyface serves plain HTTP.** On an untrusted network, put a TLS proxy in front, or the token and your data can be read in transit.
- **Keep the token secret and long.** It is read only from an environment variable, must be at least 16 characters, and is compared in constant time. Anyone who has it can run your functions.
- **anyface is not a sandbox.** Functions run in the server's process with all of its rights. Don't expose functions that run commands or code from their input to people you don't trust.
- **`Path` parameters are real file paths.** On `127.0.0.1` and in an MCP server over stdio, the caller chooses the path, and your function can read whatever that path points to. A `str` that your function opens as a file is never checked. Validate paths inside your function if that matters.
- **There is one token for everyone.** anyface has no user accounts, permissions or rate limits per person.
- **A timeout ends the wait, not the work.** Python can't stop a plain function from outside, so it goes on in the background until it returns.
- **MCP gives an AI assistant your function.** Whatever the function can do, the assistant can ask it to do. Expose only functions you're comfortable with.
- **Error messages are shown to local callers.** On a non-local REST bind, the API returns a generic message instead and logs the details to your terminal. The web form always shows the error message.

## Supported versions

Security fixes go into the latest release.
