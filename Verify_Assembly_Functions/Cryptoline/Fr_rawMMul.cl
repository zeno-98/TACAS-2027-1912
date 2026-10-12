proc main(uint64 a0, uint64 a1, uint64 a2, uint64 a3, uint64 b0, uint64 b1, uint64 b2, uint64 b3) =
{
  true
  &&
  and [ (limbs 64 [a0, a1, a2, a3]) <
            (limbs 64 [const 64 4891460686036598785,
                    const 64 2896914383306846353,
                    const 64 13281191951274694749,
                    const 64 3486998266802970665]),
            (limbs 64 [b0, b1, b2, b3]) <
            (limbs 64 [const 64 4891460686036598785,
                    const 64 2896914383306846353,
                    const 64 13281191951274694749,
                    const 64 3486998266802970665]) ]
}

(* =============================settings================================== *)
(* prime BN_128 *)
mov p0 4891460686036598785@uint64;
mov p1 2896914383306846353@uint64;
mov p2 13281191951274694749@uint64;
mov p3 3486998266802970665@uint64;

(* R=2^256 % p*)
mov R0 12436184717236109307@uint64;
mov R1 3962172157175319849@uint64;
mov R2 7381016538464732718@uint64;
mov R3 1011752739694698287@uint64;

(* np = 0xc2e1f593efffffff *)
mov np 0xc2e1f593efffffff@uint64;

(* ===========================settings end================================ *)

(* prepare *)
mov r9 np;
mov r10 0@uint64;
mov CF 0@uint1;
mov OF 0@uint1;

(* FirstLoop0 *)
mov   rdx   b0;
mull  rax   r11   a0    rdx;
mull  r8    r12   a1    rdx;
adcs  CF    r12   r12   rax   CF;
mull  rax   r13   a2    rdx;
adcs  CF    r13   r13   r8    CF;
mull  r8    r14   a3    rdx;
adcs  CF    r14   r14   rax   CF;
mov   r15   r10;
adcs  CF    r15   r15   r8    CF;

assert true && and[eq CF const 1 0, eq OF const 1 0];
assume and[eq CF 0 , eq OF 0] && true;


(* SecondLoop0 *)
mov   rdx   r9;
mull  rax   rdx   r11   rdx;
mull  r8    rax   p0    rdx;
adcs  CF    rax   rax   r11   CF;

assert eqmod rax 0 (2**64) && true;
assume rax = 0 && true;

mull  rax   r11   p1    rdx;
adcs  CF    r11   r11   r8    CF;
adcs  OF    r11   r11   r12   OF;
mull  r8    r12   p2    rdx;
adcs  CF    r12   r12   rax   CF;
adcs  OF    r12   r12   r13   OF;
mull  rax   r13   p3    rdx;
adcs  CF    r13   r13   r8    CF;
adcs  OF    r13   r13   r14   OF;
mov   r14   r10;
adcs  CF    r14   r14   rax   CF;
adcs  OF    r14   r14   r15   OF;

assert true && and[eq CF const 1 0, eq OF const 1 0];
assume and[eq CF 0 , eq OF 0] && true;

(* FirstLoop1 *)
mov   rdx   b1;
mov   r15   r10;
mull  r8    rax   a0    rdx;
adcs  CF    r11   r11   rax   CF;
adcs  OF    r12   r12   r8    OF;
mull  r8    rax   a1    rdx;
adcs  CF    r12   r12   rax   CF;
adcs  OF    r13   r13   r8    OF;
mull  r8    rax   a2    rdx;
adcs  CF    r13   r13   rax   CF;
adcs  OF    r14   r14   r8    OF;
mull  r8    rax   a3    rdx;
adcs  CF    r14   r14   rax   CF;
adcs  OF    r15   r15   r8    OF;
adcs  CF    r15   r15   r10   CF;

assert true && and[eq CF const 1 0, eq OF const 1 0];
assume and[eq CF 0 , eq OF 0] && true;

(* SecondLoop1 *)
mov   rdx   r9;
mull  rax   rdx   r11   rdx;
mull  r8    rax   p0    rdx;
adcs  CF    rax   rax   r11   CF;

assert eqmod rax 0 (2**64) && true;
assume rax = 0 && true;

mull  rax   r11   p1    rdx;
adcs  CF    r11   r11   r8    CF;
adcs  OF    r11   r11   r12   OF;
mull  r8    r12   p2    rdx;
adcs  CF    r12   r12   rax   CF;
adcs  OF    r12   r12   r13   OF;
mull  rax   r13   p3    rdx;
adcs  CF    r13   r13   r8    CF;
adcs  OF    r13   r13   r14   OF;
mov   r14   r10;
adcs  CF    r14   r14   rax   CF;
adcs  OF    r14   r14   r15   OF;

assert true && and[eq CF const 1 0, eq OF const 1 0];
assume and[eq CF 0 , eq OF 0] && true;


(* FirstLoop2 *)
mov   rdx   b2;
mov   r15   r10;
mull  r8    rax   a0    rdx;
adcs  CF    r11   r11   rax   CF;
adcs  OF    r12   r12   r8    OF;
mull  r8    rax   a1    rdx;
adcs  CF    r12   r12   rax   CF;
adcs  OF    r13   r13   r8    OF;
mull  r8    rax   a2    rdx;
adcs  CF    r13   r13   rax   CF;
adcs  OF    r14   r14   r8    OF;
mull  r8    rax   a3    rdx;
adcs  CF    r14   r14   rax   CF;
adcs  OF    r15   r15   r8    OF;
adcs  CF    r15   r15   r10   CF;

assert true && and[eq CF const 1 0, eq OF const 1 0];
assume and[eq CF 0 , eq OF 0] && true;

(* SecondLoop2 *)
mov   rdx   r9;
mull  rax   rdx   r11   rdx;
mull  r8    rax   p0    rdx;
adcs  CF    rax   rax   r11   CF;

assert eqmod rax 0 (2**64) && true;
assume rax = 0 && true;

mull  rax   r11   p1    rdx;
adcs  CF    r11   r11   r8    CF;
adcs  OF    r11   r11   r12   OF;
mull  r8    r12   p2    rdx;
adcs  CF    r12   r12   rax   CF;
adcs  OF    r12   r12   r13   OF;
mull  rax   r13   p3    rdx;
adcs  CF    r13   r13   r8    CF;
adcs  OF    r13   r13   r14   OF;
mov   r14   r10;
adcs  CF    r14   r14   rax   CF;
adcs  OF    r14   r14   r15   OF;

assert true && and[eq CF const 1 0, eq OF const 1 0];
assume and[eq CF 0 , eq OF 0] && true;

(* FirstLoop2 *)
mov   rdx   b3;
mov   r15   r10;
mull  r8    rax   a0    rdx;
adcs  CF    r11   r11   rax   CF;
adcs  OF    r12   r12   r8    OF;
mull  r8    rax   a1    rdx;
adcs  CF    r12   r12   rax   CF;
adcs  OF    r13   r13   r8    OF;
mull  r8    rax   a2    rdx;
adcs  CF    r13   r13   rax   CF;
adcs  OF    r14   r14   r8    OF;
mull  r8    rax   a3    rdx;
adcs  CF    r14   r14   rax   CF;
adcs  OF    r15   r15   r8    OF;
adcs  CF    r15   r15   r10   CF;

assert true && and[eq CF const 1 0, eq OF const 1 0];
assume and[eq CF 0 , eq OF 0] && true;

(* SecondLoop3 *)
mov   rdx   r9;
mull  rax   rdx   r11   rdx;
mull  r8    rax   p0    rdx;
adcs  CF    rax   rax   r11   CF;

assert eqmod rax 0 (2**64) && true;
assume rax = 0 && true;

mull  rax   r11   p1    rdx;
adcs  CF    r11   r11   r8    CF;
adcs  OF    r11   r11   r12   OF;
mull  r8    r12   p2    rdx;
adcs  CF    r12   r12   rax   CF;
adcs  OF    r12   r12   r13   OF;
mull  rax   r13   p3    rdx;
adcs  CF    r13   r13   r8    CF;
adcs  OF    r13   r13   r14   OF;
mov   r14   r10;
adcs  CF    r14   r14   rax   CF;
adcs  OF    r14   r14   r15   OF;

assert true && and[eq CF const 1 0, eq OF const 1 0];
assume and[eq CF 0 , eq OF 0] && true;


mov res0 r11;
mov res1 r12;
mov res2 r13;
mov res3 r14;


(* result compare with p *)
subb carry resp0 res0 p0;
sbbs carry resp1 res1 p1 carry;
sbbs carry resp2 res2 p2 carry;
sbbs carry resp3 res3 p3 carry;

cmov t0 carry res0 resp0;
cmov t1 carry res1 resp1;
cmov t2 carry res2 resp2;
cmov t3 carry res3 resp3;


{
   eqmod ((limbs 64 [a0, a1, a2, a3]) * (limbs 64 [b0, b1, b2, b3]))
         ((limbs 64 [t0, t1, t2, t3]) * (limbs 64 [R0, R1, R2, R3]))
         (limbs 64 [p0, p1, p2, p3])
            /\
   eqmod (limbs 64 [a0, a1, a2, a3] * (limbs 64 [b0, b1, b2, b3]))
         ((limbs 64 [t0, t1, t2, t3]) * 2**256)
         (limbs 64 [p0, p1, p2, p3])
   &&
   (limbs 64 [t0, t1, t2, t3]) < (limbs 64 [p0, p1, p2, p3])
}


