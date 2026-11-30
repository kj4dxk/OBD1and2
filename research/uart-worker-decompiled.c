
/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

undefined4 WinALDL_UART_receive_worker(int *param_1)

{
  int iVar1;
  byte bVar2;
  uint uVar3;
  char cVar4;
  int iVar5;
  int iVar6;
  int unaff_EDI;
  bool bVar7;
  char acStack_40c [8];
  uint uStack_404;
  undefined1 auStack_400 [1024];
  
  acStack_40c[3] = 0;
  iVar6 = 0;
  cVar4 = '\0';
  iVar1 = (**(code **)(*param_1 + 0xc))();
  if (iVar1 == 0) {
    return 1;
  }
  do {
    while (uStack_404 = (**(code **)(*param_1 + 0x10))(1), (uStack_404 & 1) == 0) {
      if (uStack_404 == 0) {
        return 0;
      }
    }
    iVar1 = (**(code **)*param_1)(auStack_400,0x400,0);
    if (iVar1 != 0) {
      iVar5 = 0;
      if (0 < iVar1) {
        uVar3 = DAT_0045b664;
        do {
          bVar7 = (_DAT_0045b668 & (int)acStack_40c[iVar5]) == 0;
          if (bVar7) {
            bVar2 = (char)((uint)unaff_EDI >> 0x18) + 1;
            unaff_EDI = (uint)bVar2 << 0x18;
            if ('\b' < (char)bVar2) {
              iVar6 = 1;
            }
          }
          else {
            unaff_EDI = 0;
          }
          switch(iVar6) {
          case 1:
            if (uVar3 != 0) {
              FUN_00401030((void *)param_1[0x11d],uVar3,0x45b264);
              uVar3 = 0;
              DAT_0045b664 = 0;
            }
            iVar6 = iVar6 + 1;
            break;
          case 2:
            if (bVar7) {
              iVar6 = 0;
            }
            else {
              cVar4 = '\0';
              iVar6 = iVar6 + 1;
            }
            break;
          case 3:
            if (bVar7) {
              cVar4 = cVar4 + -0x80;
            }
            iVar6 = iVar6 + 1;
            break;
          case 4:
            if (bVar7) {
              cVar4 = cVar4 + '@';
            }
            iVar6 = iVar6 + 1;
            break;
          case 5:
            if (bVar7) {
              cVar4 = cVar4 + ' ';
            }
            iVar6 = iVar6 + 1;
            break;
          case 6:
            if (bVar7) {
              cVar4 = cVar4 + '\x10';
            }
            iVar6 = iVar6 + 1;
            break;
          case 7:
            if (bVar7) {
              cVar4 = cVar4 + '\b';
            }
            iVar6 = iVar6 + 1;
            break;
          case 8:
            if (bVar7) {
              cVar4 = cVar4 + '\x04';
            }
            iVar6 = iVar6 + 1;
            break;
          case 9:
            if (bVar7) {
              cVar4 = cVar4 + '\x02';
            }
            iVar6 = iVar6 + 1;
            break;
          case 10:
            if (bVar7) {
              cVar4 = cVar4 + '\x01';
            }
            (&DAT_0045b264)[uVar3] = cVar4;
            uVar3 = uVar3 + 1;
            iVar6 = 2;
            DAT_0045b664 = uVar3;
          }
          iVar5 = iVar5 + 1;
        } while (iVar5 < iVar1);
      }
      acStack_40c[0] = '\0';
    }
    (**(code **)(*param_1 + 0xc))();
  } while (uStack_404 != 0);
  return 0;
}


