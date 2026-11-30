/* Function 00419780 FUN_00419780 */

void __thiscall FUN_00419780(void *this,char *param_1)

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
    ppuVar6 = &PTR_DAT_00455970;
    break;
  case 1:
    ppuVar6 = &PTR_DAT_00455880;
    break;
  case 2:
    ppuVar6 = &PTR_DAT_00455858;
    break;
  case 3:
    ppuVar6 = &PTR_DAT_00455830;
    break;
  case 4:
    ppuVar6 = &PTR_DAT_00455808;
    break;
  case 5:
    ppuVar6 = &PTR_s_CLCCMW_004557b8;
    break;
  case 6:
    ppuVar6 = &PTR_s_CLCCMW_004557e0;
    break;
  case 7:
    ppuVar6 = &PTR_DAT_00455948;
    break;
  case 8:
    ppuVar6 = &PTR_DAT_00455920;
    break;
  case 9:
    ppuVar6 = &PTR_DAT_004558f8;
    break;
  case 10:
    ppuVar6 = &PTR_DAT_004558d0;
    break;
  case 0xb:
    ppuVar6 = &PTR_DAT_004558a8;
    break;
  case 0xc:
    ppuVar6 = &PTR_DAT_00455790;
    break;
  case 0xd:
    ppuVar6 = &PTR_DAT_00455768;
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
    ppuVar6 = &PTR_DAT_0045573c;
    break;
  case 1:
    ppuVar6 = &PTR_DAT_0045564c;
    break;
  case 2:
    ppuVar6 = &PTR_DAT_00455624;
    break;
  case 3:
    ppuVar6 = &PTR_DAT_004555fc;
    break;
  case 4:
    ppuVar6 = &PTR_s_MCUIN_004555d4;
    break;
  case 5:
    ppuVar6 = &PTR_s_MCU1IO_00455584;
    break;
  case 6:
    ppuVar6 = &PTR_s_MCU1IO_004555ac;
    break;
  case 7:
    ppuVar6 = &PTR_DAT_00455714;
    break;
  case 8:
    ppuVar6 = &PTR_DAT_004556ec;
    break;
  case 9:
    ppuVar6 = &PTR_DAT_004556c4;
    break;
  case 10:
    ppuVar6 = &PTR_DAT_0045569c;
    break;
  case 0xb:
    ppuVar6 = &PTR_DAT_00455674;
    break;
  case 0xc:
    ppuVar6 = &PTR_DAT_0045555c;
    break;
  case 0xd:
    ppuVar6 = &PTR_DAT_00455534;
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
    ppuVar6 = (undefined **)&DAT_0045b22c;
    break;
  case 1:
    ppuVar6 = &PTR_s_MCU1IO_004554e4;
    break;
  case 2:
    ppuVar6 = &PTR_DAT_004554bc;
    break;
  case 3:
    ppuVar6 = &PTR_s_MCU1IO_00455494;
    break;
  case 4:
    ppuVar6 = &PTR_s_MCUOUT_0045546c;
    break;
  case 5:
    ppuVar6 = &PTR_DAT_0045541c;
    break;
  case 6:
    ppuVar6 = &PTR_DAT_00455444;
    break;
  case 7:
    ppuVar6 = (undefined **)&DAT_0045b228;
    break;
  case 8:
    ppuVar6 = (undefined **)&DAT_0045b224;
    break;
  case 9:
    ppuVar6 = (undefined **)&DAT_0045b220;
    break;
  case 10:
    ppuVar6 = (undefined **)&DAT_0045b21c;
    break;
  case 0xb:
    ppuVar6 = &PTR_s_MCUIO3__Not_in_10k_mode__0045550c;
    break;
  case 0xc:
    ppuVar6 = &PTR_s_MCU1IO_004553f4;
    break;
  case 0xd:
    ppuVar6 = (undefined **)&DAT_0045b218;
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
    ppuVar6 = &PTR_DAT_004553cc;
    break;
  case 1:
    ppuVar6 = &PTR_DAT_004552dc;
    break;
  case 2:
    ppuVar6 = (undefined **)&DAT_0045b214;
    break;
  case 3:
    ppuVar6 = &PTR_DAT_004552b4;
    break;
  case 4:
    ppuVar6 = (undefined **)&DAT_0045b210;
    break;
  case 5:
    ppuVar6 = &PTR_s_DIAGMW3_0045528c;
    break;
  case 6:
    ppuVar6 = (undefined **)&DAT_0045b20c;
    break;
  case 7:
    ppuVar6 = &PTR_s_MCUIO_004553a4;
    break;
  case 8:
    ppuVar6 = &PTR_s_MCUIO_0045537c;
    break;
  case 9:
    ppuVar6 = &PTR_s_MCUIO_00455354;
    break;
  case 10:
    ppuVar6 = &PTR_s_MCUIO_0045532c;
    break;
  case 0xb:
    ppuVar6 = &PTR_s_MCUIO_00455304;
    break;
  case 0xc:
    ppuVar6 = &PTR_DAT_00455264;
    break;
  case 0xd:
    ppuVar6 = &PTR_DAT_0045523c;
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



