/* Function 00418e50 FUN_00418e50 */

/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

void __fastcall FUN_00418e50(int param_1)

{
  char *pcVar1;
  char cVar2;
  DWORD DVar3;
  char *pcVar4;
  FILE *pFVar5;
  uint uVar6;
  int iVar7;
  uint uVar8;
  char *pcVar9;
  char *pcVar10;
  CHAR local_98 [152];
  
  if (*(int *)(param_1 + 0xe9e8) != 0) {
    DVar3 = timeGetTime();
    pcVar1 = (char *)(param_1 + 0xeab8);
    FUN_0042ca5e(pcVar1,&DAT_004541d8,
                 SUB84((double)((float)(DVar3 - *(int *)(param_1 + 0xe9ec)) * _DAT_00449c4c),0));
    if (*(int *)(param_1 + 0xe9d4) != 0) {
      switch(*(undefined4 *)(param_1 + 0x1a2c)) {
      case 0:
        FUN_00418060((void *)(param_1 + 4),pcVar1);
        break;
      case 1:
        FUN_00418060((void *)(param_1 + 0x19c),pcVar1);
        break;
      case 2:
        FUN_00418060((void *)(param_1 + 0x3ac),pcVar1);
        break;
      case 3:
        FUN_00418060((void *)(param_1 + 0x55c),pcVar1);
        break;
      case 4:
        FUN_00418060((void *)(param_1 + 0x6e8),pcVar1);
        break;
      case 5:
        FUN_00418060((void *)(param_1 + 0xa78),pcVar1);
        break;
      case 6:
        FUN_00418060((void *)(param_1 + 0x8b0),pcVar1);
        break;
      case 7:
        FUN_00418060((void *)(param_1 + 0xc40),pcVar1);
        break;
      case 8:
        FUN_00418060((void *)(param_1 + 0xe50),pcVar1);
        break;
      case 9:
        FUN_00418060((void *)(param_1 + 0x106c),pcVar1);
        break;
      case 10:
        FUN_00418060((void *)(param_1 + 0x127c),pcVar1);
        break;
      case 0xb:
        FUN_00418060((void *)(param_1 + 0x1480),pcVar1);
        break;
      case 0xc:
        FUN_00418060((void *)(param_1 + 0x16c0),pcVar1);
        break;
      case 0xd:
        FUN_00418060((void *)(param_1 + 0x184c),pcVar1);
        break;
      default:
        FUN_00423500();
        _strrchr(s_C__Data_source_DevStudio__vette__00454474,0x5c);
        pcVar4 = FUN_0041a7a0(param_1);
        FUN_0042ca5e(local_98,(byte *)s_Missing_case___s__in___s__row__d_0045442c,pcVar4);
        MessageBoxA((HWND)0x0,local_98,s_Error_00454424,0x10);
      }
    }
    if (*(int *)(param_1 + 0xe9d8) != 0) {
      switch(*(undefined4 *)(param_1 + 0x1a2c)) {
      case 0:
        FUN_00412800((void *)(param_1 + 4),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 1:
        FUN_00410e90((void *)(param_1 + 0x19c),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 2:
        FUN_00415930((void *)(param_1 + 0x3ac),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 3:
        FUN_00404920((void *)(param_1 + 0x55c),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 4:
        FUN_00413fa0((void *)(param_1 + 0x6e8),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 5:
        FUN_00406b60((void *)(param_1 + 0xa78),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 6:
        FUN_004038e0((void *)(param_1 + 0x8b0),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 7:
        FUN_00408010((void *)(param_1 + 0xc40),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 8:
        FUN_00409b60((void *)(param_1 + 0xe50),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 9:
        FUN_0040b650((void *)(param_1 + 0x106c),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 10:
        FUN_0040f320((void *)(param_1 + 0x127c),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 0xb:
        FUN_0040d510((void *)(param_1 + 0x1480),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 0xc:
        FUN_00404920((void *)(param_1 + 0x16c0),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      case 0xd:
        FUN_00417470((void *)(param_1 + 0x184c),pcVar1,*(int *)(param_1 + 0xe9e4));
        break;
      default:
        FUN_00423500();
        _strrchr(s_C__Data_source_DevStudio__vette__00454474,0x5c);
        pcVar4 = FUN_0041a7a0(param_1);
        FUN_0042ca5e(local_98,(byte *)s_Missing_case___s__in___s__row__d_0045442c,pcVar4);
        MessageBoxA((HWND)0x0,local_98,s_Error_00454424,0x10);
      }
    }
    if (*(int *)(param_1 + 0xe9dc) != 0) {
      switch(*(undefined4 *)(param_1 + 0x1a2c)) {
      case 0:
        FUN_00412050((void *)(param_1 + 4),pcVar1);
        break;
      case 1:
        FUN_004104e0((void *)(param_1 + 0x19c),pcVar1);
        break;
      case 2:
        FUN_004150f0((void *)(param_1 + 0x3ac),pcVar1);
        break;
      case 3:
        FUN_00405680((void *)(param_1 + 0x55c),pcVar1);
        break;
      case 4:
        FUN_00413710((void *)(param_1 + 0x6e8),pcVar1);
        break;
      case 5:
        FUN_004063c0((void *)(param_1 + 0xa78),pcVar1);
        break;
      case 6:
        FUN_00403080((void *)(param_1 + 0x8b0),pcVar1);
        break;
      case 7:
        FUN_00407720((void *)(param_1 + 0xc40),pcVar1);
        break;
      case 8:
        FUN_00409200((void *)(param_1 + 0xe50),pcVar1);
        break;
      case 9:
        FUN_0040ad00((void *)(param_1 + 0x106c),pcVar1);
        break;
      case 10:
        FUN_0040ea50((void *)(param_1 + 0x127c),pcVar1);
        break;
      case 0xb:
        FUN_0040ca70((void *)(param_1 + 0x1480),pcVar1);
        break;
      case 0xc:
        FUN_00405680((void *)(param_1 + 0x16c0),pcVar1);
        break;
      case 0xd:
        FUN_00416b30((void *)(param_1 + 0x184c),pcVar1);
        break;
      default:
        FUN_00423500();
        _strrchr(s_C__Data_source_DevStudio__vette__00454474,0x5c);
        pcVar4 = FUN_0041a7a0(param_1);
        FUN_0042ca5e(local_98,(byte *)s_Missing_case___s__in___s__row__d_0045442c,pcVar4);
        MessageBoxA((HWND)0x0,local_98,s_Error_00454424,0x10);
      }
    }
    if (*(int *)(param_1 + 0xe9e0) != 0) {
      switch(*(undefined4 *)(param_1 + 0x1a2c)) {
      case 0:
        FUN_00412de0((void *)(param_1 + 4),pcVar1);
        break;
      case 1:
        FUN_0040bda0((void *)(param_1 + 0x19c),pcVar1);
        break;
      case 2:
        FUN_00415f40((void *)(param_1 + 0x3ac),pcVar1);
        break;
      case 3:
        FUN_00405c20((void *)(param_1 + 0x55c),pcVar1);
        break;
      case 4:
        FUN_004145e0((void *)(param_1 + 0x6e8),pcVar1);
        break;
      case 5:
        FUN_00403ee0((void *)(param_1 + 0xa78),pcVar1);
        break;
      case 6:
        FUN_00403ee0((void *)(param_1 + 0x8b0),pcVar1);
        break;
      case 7:
        FUN_00408710((void *)(param_1 + 0xc40),pcVar1);
        break;
      case 8:
        FUN_0040a2c0((void *)(param_1 + 0xe50),pcVar1);
        break;
      case 9:
        FUN_0040bda0((void *)(param_1 + 0x106c),pcVar1);
        break;
      case 10:
        FUN_0040fa20((void *)(param_1 + 0x127c),pcVar1);
        break;
      case 0xb:
        FUN_0040dda0((void *)(param_1 + 0x1480),pcVar1);
        break;
      case 0xc:
        FUN_00405c20((void *)(param_1 + 0x16c0),pcVar1);
        break;
      case 0xd:
        FUN_00417ba0((void *)(param_1 + 0x184c),pcVar1);
        break;
      default:
        FUN_00423500();
        _strrchr(s_C__Data_source_DevStudio__vette__00454474,0x5c);
        pcVar4 = FUN_0041a7a0(param_1);
        FUN_0042ca5e(local_98,(byte *)s_Missing_case___s__in___s__row__d_0045442c,pcVar4);
        MessageBoxA((HWND)0x0,local_98,s_Error_00454424,0x10);
      }
    }
    uVar6 = 0xffffffff;
    pcVar4 = &DAT_00454410;
    do {
      pcVar10 = pcVar4;
      if (uVar6 == 0) break;
      uVar6 = uVar6 - 1;
      pcVar10 = pcVar4 + 1;
      cVar2 = *pcVar4;
      pcVar4 = pcVar10;
    } while (cVar2 != '\0');
    uVar6 = ~uVar6;
    iVar7 = -1;
    pcVar4 = pcVar1;
    do {
      pcVar9 = pcVar4;
      if (iVar7 == 0) break;
      iVar7 = iVar7 + -1;
      pcVar9 = pcVar4 + 1;
      cVar2 = *pcVar4;
      pcVar4 = pcVar9;
    } while (cVar2 != '\0');
    pcVar4 = pcVar10 + -uVar6;
    pcVar10 = pcVar9 + -1;
    for (uVar8 = uVar6 >> 2; uVar8 != 0; uVar8 = uVar8 - 1) {
      *(undefined4 *)pcVar10 = *(undefined4 *)pcVar4;
      pcVar4 = pcVar4 + 4;
      pcVar10 = pcVar10 + 4;
    }
    for (uVar6 = uVar6 & 3; uVar6 != 0; uVar6 = uVar6 - 1) {
      *pcVar10 = *pcVar4;
      pcVar4 = pcVar4 + 1;
      pcVar10 = pcVar10 + 1;
    }
    pFVar5 = (FILE *)FUN_0042cdbf((LPCSTR)(param_1 + 0xe9f0),&DAT_0045440c);
    if (pFVar5 != (FILE *)0x0) {
      FUN_0042cd40(pcVar1,(int *)pFVar5);
      FUN_0042ccc3(pFVar5);
      return;
    }
    *(undefined4 *)(param_1 + 0xe9e8) = 0;
    MessageBoxA((HWND)0x0,(LPCSTR)(param_1 + 0xe9f0),s_Unable_to_create_file_004543e4,0x10);
  }
  return;
}



