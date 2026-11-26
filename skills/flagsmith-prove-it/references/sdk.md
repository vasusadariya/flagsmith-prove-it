# Wrapping code and tracking events

Wrap only the changed code path. Keep the old path as the control so cleanup can delete one branch.

```js
const variant = flagsmith.getValue("<flag>") ?? "control";
if (variant === "treatment") { /* new code */ } else { /* old code */ }
```

Exposure and conversion events are recorded with the Flagsmith SDK (JavaScript, React, Python, Java,
Node.js, Go, Flutter). TODO: add the exact event-tracking call after the Day 1 risk check.

Mark wrapped blocks with `// prove-it:<flag>:start` and `// prove-it:<flag>:end` so cleanup can find them with grep.
