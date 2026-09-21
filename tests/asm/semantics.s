	.text
	addc d1,d0
	subc d1,d0
	and d1,d0
	not d0
	btst 1,d0
	btst 1,(4,a0)
	bset 1,(4,a0)
	bclr 1,(4,a0)
	mul d1,d0
	div d1,d0
	divu d1,d0
	mov sp,(4,a0)
	movm [d2,d3,a2,a3,other],(sp)
	movm (sp),[d2,d3,a2,a3,other]
	call target,[d2,d3,a2,a3,other],44
target:
	ret [d2,d3,a2,a3,other],44
	retf [d2,d3,a2,a3,other],44
	break
