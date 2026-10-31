/*FUNC _init */

int _init(EVP_PKEY_CTX *ctx)

{
  int iVar1;
  
  iVar1 = 0;
  if (PTR___gmon_start___00103ff8 != (undefined *)0x0) {
    iVar1 = (*(code *)PTR___gmon_start___00103ff8)();
  }
  return iVar1;
}


/*FUNC deregister_tm_clones */

/* WARNING: Removing unreachable block (ram,0x00101053) */
/* WARNING: Removing unreachable block (ram,0x0010105f) */

void deregister_tm_clones(void)

{
  return;
}


/*FUNC register_tm_clones */

/* WARNING: Removing unreachable block (ram,0x00101094) */
/* WARNING: Removing unreachable block (ram,0x001010a0) */

void register_tm_clones(void)

{
  return;
}


/*FUNC __do_global_dtors_aux */

void __do_global_dtors_aux(void)

{
  if (completed_0 != '\0') {
    return;
  }
  if (PTR___cxa_finalize_00103fe0 != (undefined *)0x0) {
    __cxa_finalize(__dso_handle);
  }
  deregister_tm_clones();
  completed_0 = 1;
  return;
}


/*FUNC transformi */

void transformi(long param_1,long param_2)

{
  int local_c;
  
  for (local_c = 0; local_c < 3; local_c = local_c + 1) {
    *(double *)(param_1 + (long)local_c * 8) =
         *(double *)(param_2 + (long)local_c * 8) +
         *(double *)(param_1 + (long)local_c * 8) / *(double *)(param_2 + (long)(local_c + 3) * 8);
  }
  return;
}


/*FUNC _fini */

void _fini(void)

{
  return;
}


