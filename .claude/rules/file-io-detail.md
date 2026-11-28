---
paths:
  - "**/*.csv"
  - "**/*.tsv"
  - "**/*.json"
  - "**/*.jsonl"
  - "**/*.parquet"
  - "**/*.sql"
  - "**/*.ttl"
  - "**/*.owl"
  - "**/*.rdf"
  - "**/*.nt"
  - "**/*.drawio"
  - "**/*.tex"
  - "**/*.bib"
  - "**/*.log"
  - "**/*.yaml"
  - "**/*.yml"
  - "data/**"
  - "datasets/**"
---

# File Reading and Writing Detail (detail of `file-read-write.md`)

> **On-demand detail.** This file is path-scoped: Claude Code loads it only when a matching file is read or edited. Read it directly before starting a task of this kind even if no matching file has been opened yet. Split out of the always-on rule set on 2026-10-14 (mirroring project-veritas) to stay under the 150k-char instruction limit; content is unchanged.

## File Reading

### Pre-read analysis
- Always obtain file metadata before reading:
  - File size in bytes
  - Estimated line count when feasible
  - Encoding
  - Permissions and ownership
  - Last modified timestamp
- Refuse to load entire files into memory when size exceeds safe thresholds.
- Log metadata before processing.

### Chunked reading
- Break large files into manageable chunks when operating in code mode.
- Use fixed chunk sizes based on:
  - Line count (for text files)
  - Byte size (for binary files)
- Process chunks sequentially.
- Never assume the file fits in memory.
- Always delete temporary chunk files after successful processing.
- If processing fails, keep chunks only if required for debugging.

### Streaming and buffering
- Use buffered readers for all file input.
- Prefer streaming APIs over loading full file contents.
- Explicitly define buffer sizes when working with large files.

### Resource safety
- Always use try-with-resources for file streams and readers.
- Always implement try-catch-finally blocks:
  - `try`: main file operations
  - `catch`: log and classify errors
  - `finally`: close resources and clean temporary files

### Validation
- Validate encoding before parsing.
- Detect and handle:
  - Truncated files
  - Corrupted lines
  - Unexpected binary data
- Fail fast on invalid structure when appropriate.

---

## File Writing

### Pre-write analysis
- Obtain metadata of the target file or destination directory:
  - Existing file size
  - Available disk space
  - Permissions
  - Filesystem type
- Estimate output size before writing.
- Abort if insufficient disk space is detected.

### Chunked writing
- Write data in small, deterministic chunks.
- Append chunks sequentially to the destination file.
- Flush buffers after each chunk for critical files.
- Never write large files in a single memory operation.

### Safe modification workflow

Preferred approaches:

#### Option A: Chunk-edit-reassemble
1. Create backup of original file.
2. Split original file into ordered chunks:
   - Example: 100 lines per chunk
3. Modify only the required chunks.
4. Reassemble chunks into a new file.
5. Validate integrity.
6. Replace the original file.
7. Remove temporary chunks.
8. Keep backup unless explicitly told to delete it.

#### Option B: Versioned replacement
1. Write new file in chunks as `<filename>-v<version>.ext`
2. Validate file content and size.
3. Delete original file.
4. Rename new file to original filename.
5. Keep previous version as backup unless instructed otherwise.

### Streaming and buffering
- Always use buffered writers.
- Avoid holding full file contents in memory.
- Define buffer sizes explicitly for large outputs.

### Resource safety
- Use try-with-resources for writers and streams.
- Use try-catch-finally blocks:
  - Catch and log partial writes
  - Ensure file handles are closed
  - Clean temporary files on failure

### Atomicity and consistency
- Prefer atomic file replacement when supported by the filesystem.
- Avoid leaving partially written files with the final filename.
- Use temporary filenames during writes, then rename.

### Validation after writing
- Verify:
  - File size
  - Line count (if applicable)
  - Checksums for critical files
- Confirm encoding correctness.
- Confirm file permissions.

---

## Error Handling and Logging

- Log all file operations:
  - Read start and completion
  - Write start and completion
  - Chunk creation and deletion
  - Backup creation
  - Failures and exceptions
- Include:
  - File path
  - File size
  - Operation type
  - Timestamp
  - Error stack trace

---

## Security Considerations

- Never trust file paths from unvalidated input.
- Prevent directory traversal.
- Avoid following symbolic links unless explicitly required.
- Restrict write operations to approved directories.
- Sanitize filenames.

---

## Cleanup Rules

- Always delete:
  - Temporary chunk files
  - Temporary output files
  - Intermediate buffers stored on disk
- Never delete:
  - Backups
  - Versioned files
  unless explicitly instructed.

---

## Performance Guidelines

- Prefer sequential disk access.
- Avoid random seeking in large files.
- Use reasonable buffer sizes:
  - Typically 8 KB to 1 MB depending on context
- Parallelize chunk processing only when file ordering is not required.

---
