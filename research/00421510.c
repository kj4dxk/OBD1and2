/* Function 00421510 FUN_00421510 */

/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

undefined4 __fastcall FUN_00421510(void *param_1)

{
  char cVar1;
  bool bVar2;
  int iVar3;
  int *piVar4;
  void *pvVar5;
  HANDLE pvVar6;
  DWORD DVar7;
  undefined3 extraout_var;
  uint uVar8;
  uint uVar9;
  char *pcVar10;
  char *pcVar11;
  LPCSTR local_14;
  int local_10;
  void *local_c;
  undefined1 *puStack_8;
  int local_4;
  
  puStack_8 = &LAB_00446f60;
  local_c = ExceptionList;
  local_14 = PTR_DAT_00459580;
  local_4 = 0;
  ExceptionList = &local_c;
  iVar3 = FUN_00443136();
  pvVar5 = *(void **)(iVar3 + 4);
  piVar4 = (int *)FUN_00443661();
  local_4._0_1_ = 1;
  FUN_0043f591(&local_14,piVar4);
  local_4 = (uint)local_4._1_3_ << 8;
  FUN_0043f49c(&local_10);
  pvVar5 = FUN_004435f5(pvVar5,s_WINALDL_004540f4,s_COMBAUD_004540ec,(void *)0x960);
  _DAT_0045b668 = 0x10;
  pvVar6 = CreateFileA(local_14,0xc0000000,0,(LPSECURITY_ATTRIBUTES)0x0,3,0xc0000080,(HANDLE)0x0);
  *(HANDLE *)((int)param_1 + 4) = pvVar6;
  if (pvVar6 != (HANDLE)0xffffffff) {
    pvVar6 = CreateEventA((LPSECURITY_ATTRIBUTES)0x0,1,0,(LPCSTR)0x0);
    *(HANDLE *)((int)param_1 + 0x28) = pvVar6;
    if (pvVar6 != (HANDLE)0x0) {
      pvVar6 = CreateEventA((LPSECURITY_ATTRIBUTES)0x0,1,0,(LPCSTR)0x0);
      *(HANDLE *)((int)param_1 + 0x3c) = pvVar6;
      if (pvVar6 != (HANDLE)0x0) {
        pvVar6 = CreateEventA((LPSECURITY_ATTRIBUTES)0x0,1,0,(LPCSTR)0x0);
        *(HANDLE *)((int)param_1 + 0x54) = pvVar6;
      }
    }
    if (((*(int *)((int)param_1 + 0x28) != 0) && (*(int *)((int)param_1 + 0x3c) != 0)) &&
       (*(int *)((int)param_1 + 0x54) != 0)) {
      FUN_004217c0(param_1,(DWORD)pvVar5);
      FUN_00421820(param_1,'\0','\b','\0');
      FUN_004218a0(param_1,0,0,0,'\0','\0');
      FUN_004219a0(param_1,0x400,0x400);
      FUN_004219e0(param_1,0xffffffff,0,0);
      FUN_00421a50(param_1,0,1000);
      FUN_00421e50(param_1,0);
      SetCommMask(*(HANDLE *)((int)param_1 + 4),1);
      PurgeComm(*(HANDLE *)((int)param_1 + 4),0xf);
      goto LAB_00421692;
    }
  }
  DVar7 = GetLastError();
  *(DWORD *)((int)param_1 + 0x10) = DVar7;
LAB_00421692:
  if ((*(int *)((int)param_1 + 4) == -1) || (*(int *)((int)param_1 + 0x10) != 0)) {
    uVar8 = 0xffffffff;
    pcVar10 = s_Error_00454424;
    do {
      pcVar11 = pcVar10;
      if (uVar8 == 0) break;
      uVar8 = uVar8 - 1;
      pcVar11 = pcVar10 + 1;
      cVar1 = *pcVar10;
      pcVar10 = pcVar11;
    } while (cVar1 != '\0');
    uVar8 = ~uVar8;
    local_4 = 0xffffffff;
    pcVar10 = pcVar11 + -uVar8;
    pcVar11 = (char *)((int)param_1 + 0x45c);
    for (uVar9 = uVar8 >> 2; uVar9 != 0; uVar9 = uVar9 - 1) {
      *(undefined4 *)pcVar11 = *(undefined4 *)pcVar10;
      pcVar10 = pcVar10 + 4;
      pcVar11 = pcVar11 + 4;
    }
    for (uVar8 = uVar8 & 3; uVar8 != 0; uVar8 = uVar8 - 1) {
      *pcVar11 = *pcVar10;
      pcVar10 = pcVar10 + 1;
      pcVar11 = pcVar11 + 1;
    }
    FUN_0043f49c((int *)&local_14);
    ExceptionList = local_c;
    return 1;
  }
  bVar2 = FUN_00421ab0(param_1,(LPTHREAD_START_ROUTINE)&LAB_00421240,(LPVOID)0x0);
  if (CONCAT31(extraout_var,bVar2) != 0) {
    Sleep(400);
  }
  uVar8 = 0xffffffff;
  pcVar10 = &DAT_00458ae8;
  do {
    pcVar11 = pcVar10;
    if (uVar8 == 0) break;
    uVar8 = uVar8 - 1;
    pcVar11 = pcVar10 + 1;
    cVar1 = *pcVar10;
    pcVar10 = pcVar11;
  } while (cVar1 != '\0');
  uVar8 = ~uVar8;
  local_4 = 0xffffffff;
  pcVar10 = pcVar11 + -uVar8;
  pcVar11 = (char *)((int)param_1 + 0x45c);
  for (uVar9 = uVar8 >> 2; uVar9 != 0; uVar9 = uVar9 - 1) {
    *(undefined4 *)pcVar11 = *(undefined4 *)pcVar10;
    pcVar10 = pcVar10 + 4;
    pcVar11 = pcVar11 + 4;
  }
  for (uVar8 = uVar8 & 3; uVar8 != 0; uVar8 = uVar8 - 1) {
    *pcVar11 = *pcVar10;
    pcVar10 = pcVar10 + 1;
    pcVar11 = pcVar11 + 1;
  }
  FUN_0043f49c((int *)&local_14);
  ExceptionList = local_c;
  return 0;
}



