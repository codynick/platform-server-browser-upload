# My Blocks

1. Open **General > My Blocks > Make a Block**.
2. Name the block and add Number, Text or Boolean inputs as needed.
3. Place ordinary command blocks inside the new pink **define** block.
4. Drag its input reporters from My Blocks into that definition. These inputs
   are local to each call; a global variable with the same name is separate.
5. Drag a call from My Blocks into a start/loop stack and enter literals or
   connect variables. A definition alone does not execute.

Example: define `Blink` with Number input `count`. Put a repeat using `count`
inside its mouth, then RGB LED on, wait, RGB LED clear, wait inside the repeat.
Call `Blink 3` from a start block. Choose Hardware or Simulation on those RGB
LED blocks inside the definition. Calls may contain calls to other My Blocks.

Right-click a definition or call to edit the signature. Renaming and reordering
keep inputs by ID. Removing an input removes its socket; real connected blocks
detach. Changing its type can detach an incompatible block. Undo restores edits.
Right-click a call to jump to its definition. Duplicating a definition creates
an independent copy, including its local parameter references and self-calls.

Save/download/share the complete project to retain definitions and calls.
The published viewer can render them. Existing projects need no conversion.

**Generate Python** in My Blocks, or the normal Python preview, creates async
functions and awaited calls. **Use in Python editor** transfers the result,
asking before replacing an existing different Python program. Keep Blocks as
the source for subsequent block edits. Generated code uses the platform's
browser bridge; this preview is for the online Python editor.

The first version provides command blocks, without return values or defaults
beyond 0, empty text and false. It supports up to 100 definitions and ten inputs
per definition. Calls validate input types and stop at a depth of 32. A removed
definition or parameter is flagged and cannot run when reachable. Stop remains
available inside loops and nested calls. Break/continue cannot escape a custom
block into a caller's loop. Definition editing is disabled in read-only views.
