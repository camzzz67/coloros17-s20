    .text
    .global _start
    .type _start, %function
_start:
    mov x3, sp
    ldr x0, [x3]          /* argc */
    add x1, x3, #8        /* argv */
    add x2, x1, x0, lsl #3
    add x2, x2, #8        /* envp */
    bl netbpfload_wrap_main
    mov w0, #127
    mov x8, #94           /* exit_group */
    svc #0
    b .
    .size _start, .-_start
