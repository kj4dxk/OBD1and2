/* Function 00419f90 FUN_00419f90 */

void __thiscall FUN_00419f90(void *this,char *param_1)

{
  char cVar1;
  char *pcVar2;
  uint uVar3;
  int iVar4;
  uint uVar5;
  undefined **ppuVar6;
  char *pcVar7;
  char *pcVar8;
  int local_a4;
  undefined **local_a0;
  undefined **local_9c;
  CHAR local_98 [152];
  
  switch(*(undefined4 *)((int)this + 0x1a2c)) {
  case 0:
    ppuVar6 = &PTR_DAT_0045677c;
    break;
  case 1:
    ppuVar6 = &PTR_DAT_0045668c;
    break;
  case 2:
    ppuVar6 = &PTR_DAT_00456664;
    break;
  case 3:
    ppuVar6 = &PTR_DAT_0045663c;
    break;
  case 4:
    ppuVar6 = &PTR_DAT_00456614;
    break;
  case 5:
    ppuVar6 = &PTR_DAT_004565c4;
    break;
  case 6:
    ppuVar6 = &PTR_DAT_004565ec;
    break;
  case 7:
    ppuVar6 = &PTR_DAT_00456754;
    break;
  case 8:
    ppuVar6 = &PTR_DAT_0045672c;
    break;
  case 9:
    ppuVar6 = &PTR_DAT_00456704;
    break;
  case 10:
    ppuVar6 = &PTR_DAT_004566dc;
    break;
  case 0xb:
    ppuVar6 = &PTR_DAT_004566b4;
    break;
  case 0xc:
    ppuVar6 = &PTR_DAT_0045659c;
    break;
  case 0xd:
    ppuVar6 = &PTR_DAT_00456574;
    break;
  default:
    FUN_00423500();
    _strrchr(s_C__Data_source_DevStudio__vette__00454474,0x5c);
    pcVar2 = FUN_0041a7a0((int)this);
    FUN_0042ca5e(local_98,(byte *)s_Missing_case___s__in___s__row__d_0045442c,pcVar2);
    MessageBoxA((HWND)0x0,local_98,s_Error_00454424,0x10);
    ppuVar6 = this;
  }
  local_a4 = 0;
  if (*ppuVar6 != (undefined *)0x0) {
    local_a0 = ppuVar6;
    do {
      if (0 < local_a4) {
        uVar3 = 0xffffffff;
        pcVar2 = &DAT_004541e8;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = *ppuVar6;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = &DAT_00455764;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = *local_a0;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
      }
      local_a0 = local_a0 + 1;
      local_a4 = local_a4 + 1;
    } while (*local_a0 != (undefined *)0x0);
  }
  switch(*(undefined4 *)((int)this + 0x1a2c)) {
  case 0:
    ppuVar6 = &PTR_DAT_0045654c;
    break;
  case 1:
    ppuVar6 = &PTR_DAT_0045645c;
    break;
  case 2:
    ppuVar6 = &PTR_DAT_00456434;
    break;
  case 3:
    ppuVar6 = &PTR_DAT_0045640c;
    break;
  case 4:
    ppuVar6 = &PTR_DAT_004563e4;
    break;
  case 5:
    ppuVar6 = &PTR_DAT_00456394;
    break;
  case 6:
    ppuVar6 = &PTR_DAT_004563bc;
    break;
  case 7:
    ppuVar6 = &PTR_DAT_00456524;
    break;
  case 8:
    ppuVar6 = &PTR_DAT_004564fc;
    break;
  case 9:
    ppuVar6 = &PTR_DAT_004564d4;
    break;
  case 10:
    ppuVar6 = &PTR_DAT_004564ac;
    break;
  case 0xb:
    ppuVar6 = &PTR_DAT_00456484;
    break;
  case 0xc:
    ppuVar6 = &PTR_DAT_0045636c;
    break;
  case 0xd:
    ppuVar6 = &PTR_DAT_00456344;
    break;
  default:
    FUN_00423500();
    _strrchr(s_C__Data_source_DevStudio__vette__00454474,0x5c);
    pcVar2 = FUN_0041a7a0((int)this);
    FUN_0042ca5e(local_98,(byte *)s_Missing_case___s__in___s__row__d_0045442c,pcVar2);
    MessageBoxA((HWND)0x0,local_98,s_Error_00454424,0x10);
  }
  local_a4 = 0;
  if (*ppuVar6 != (undefined *)0x0) {
    local_a0 = ppuVar6;
    do {
      if (0 < local_a4) {
        uVar3 = 0xffffffff;
        pcVar2 = &DAT_004541e8;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = *ppuVar6;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = &DAT_00455764;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = *local_a0;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
      }
      local_a0 = local_a0 + 1;
      local_a4 = local_a4 + 1;
    } while (*local_a0 != (undefined *)0x0);
  }
  switch(*(undefined4 *)((int)this + 0x1a2c)) {
  case 0:
    ppuVar6 = &PTR_DAT_0045631c;
    break;
  case 1:
    ppuVar6 = &PTR_DAT_0045622c;
    break;
  case 2:
    ppuVar6 = &PTR_DAT_00456204;
    break;
  case 3:
    ppuVar6 = &PTR_DAT_004561dc;
    break;
  case 4:
    ppuVar6 = &PTR_DAT_004561b4;
    break;
  case 5:
    ppuVar6 = &PTR_DAT_00456164;
    break;
  case 6:
    ppuVar6 = &PTR_DAT_0045618c;
    break;
  case 7:
    ppuVar6 = &PTR_DAT_004562f4;
    break;
  case 8:
    ppuVar6 = &PTR_DAT_004562cc;
    break;
  case 9:
    ppuVar6 = &PTR_DAT_004562a4;
    break;
  case 10:
    ppuVar6 = &PTR_DAT_0045627c;
    break;
  case 0xb:
    ppuVar6 = &PTR_DAT_00456254;
    break;
  case 0xc:
    ppuVar6 = &PTR_DAT_0045613c;
    break;
  case 0xd:
    ppuVar6 = &PTR_DAT_00456114;
    break;
  default:
    FUN_00423500();
    _strrchr(s_C__Data_source_DevStudio__vette__00454474,0x5c);
    pcVar2 = FUN_0041a7a0((int)this);
    FUN_0042ca5e(local_98,(byte *)s_Missing_case___s__in___s__row__d_0045442c,pcVar2);
    MessageBoxA((HWND)0x0,local_98,s_Error_00454424,0x10);
  }
  local_a4 = 0;
  if (*ppuVar6 != (undefined *)0x0) {
    local_a0 = ppuVar6;
    do {
      if (0 < local_a4) {
        uVar3 = 0xffffffff;
        pcVar2 = &DAT_004541e8;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = *ppuVar6;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = &DAT_00455764;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = *local_a0;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
      }
      local_a0 = local_a0 + 1;
      local_a4 = local_a4 + 1;
    } while (*local_a0 != (undefined *)0x0);
  }
  switch(*(undefined4 *)((int)this + 0x1a2c)) {
  case 0:
    ppuVar6 = (undefined **)&DAT_0045b25c;
    break;
  case 1:
    ppuVar6 = (undefined **)&DAT_0045b24c;
    break;
  case 2:
    ppuVar6 = (undefined **)&DAT_0045b248;
    break;
  case 3:
    ppuVar6 = (undefined **)&DAT_0045b244;
    break;
  case 4:
    ppuVar6 = (undefined **)&DAT_0045b240;
    break;
  case 5:
    ppuVar6 = (undefined **)&DAT_0045b238;
    break;
  case 6:
    ppuVar6 = (undefined **)&DAT_0045b23c;
    break;
  case 7:
    ppuVar6 = &PTR_s_MALFFLG4_004560ec;
    break;
  case 8:
    ppuVar6 = (undefined **)&DAT_0045b258;
    break;
  case 9:
    ppuVar6 = (undefined **)&DAT_0045b254;
    break;
  case 10:
    ppuVar6 = &PTR_s_MALFFLG4_004560c4;
    break;
  case 0xb:
    ppuVar6 = (undefined **)&DAT_0045b250;
    break;
  case 0xc:
    ppuVar6 = (undefined **)&DAT_0045b234;
    break;
  case 0xd:
    ppuVar6 = (undefined **)&DAT_0045b230;
    break;
  default:
    FUN_00423500();
    _strrchr(s_C__Data_source_DevStudio__vette__00454474,0x5c);
    pcVar2 = FUN_0041a7a0((int)this);
    FUN_0042ca5e(local_98,(byte *)s_Missing_case___s__in___s__row__d_0045442c,pcVar2);
    MessageBoxA((HWND)0x0,local_98,s_Error_00454424,0x10);
  }
  local_a4 = 0;
  if (*ppuVar6 != (undefined *)0x0) {
    local_9c = ppuVar6;
    do {
      if (0 < local_a4) {
        uVar3 = 0xffffffff;
        pcVar2 = &DAT_004541e8;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = *ppuVar6;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = &DAT_00455764;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
        uVar3 = 0xffffffff;
        pcVar2 = *local_9c;
        do {
          pcVar8 = pcVar2;
          if (uVar3 == 0) break;
          uVar3 = uVar3 - 1;
          pcVar8 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar8;
        } while (cVar1 != '\0');
        uVar3 = ~uVar3;
        iVar4 = -1;
        pcVar2 = param_1;
        do {
          pcVar7 = pcVar2;
          if (iVar4 == 0) break;
          iVar4 = iVar4 + -1;
          pcVar7 = pcVar2 + 1;
          cVar1 = *pcVar2;
          pcVar2 = pcVar7;
        } while (cVar1 != '\0');
        pcVar2 = pcVar8 + -uVar3;
        pcVar8 = pcVar7 + -1;
        for (uVar5 = uVar3 >> 2; uVar5 != 0; uVar5 = uVar5 - 1) {
          *(undefined4 *)pcVar8 = *(undefined4 *)pcVar2;
          pcVar2 = pcVar2 + 4;
          pcVar8 = pcVar8 + 4;
        }
        for (uVar3 = uVar3 & 3; uVar3 != 0; uVar3 = uVar3 - 1) {
          *pcVar8 = *pcVar2;
          pcVar2 = pcVar2 + 1;
          pcVar8 = pcVar8 + 1;
        }
      }
      local_9c = local_9c + 1;
      local_a4 = local_a4 + 1;
    } while (*local_9c != (undefined *)0x0);
  }
  return;
}



