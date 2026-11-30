/* Function 0041a8c0 FUN_0041a8c0 */

void __fastcall FUN_0041a8c0(int param_1)

{
  char *pcVar1;
  CHAR local_98 [152];
  
  switch(*(undefined4 *)(param_1 + 0x1a2c)) {
  case 0:
    FUN_004119e0(param_1 + 4);
    return;
  case 1:
    FUN_0040ff90(param_1 + 0x19c);
    return;
  case 2:
    FUN_00414a50(param_1 + 0x3ac);
    return;
  case 3:
    FUN_00404300(param_1 + 0x55c);
    return;
  case 4:
    FUN_00413230(param_1 + 0x6e8);
    return;
  case 5:
    FUN_00405fa0(param_1 + 0xa78);
    return;
  case 6:
    FUN_00402a70(param_1 + 0x8b0);
    return;
  case 7:
    FUN_00407260(param_1 + 0xc40);
    return;
  case 8:
    FUN_00408c70(param_1 + 0xe50);
    return;
  case 9:
    FUN_0040a810(param_1 + 0x106c);
    return;
  case 10:
    FUN_0040e2f0(param_1 + 0x127c);
    return;
  case 0xb:
    FUN_0040c2e0(param_1 + 0x1480);
    return;
  case 0xc:
    FUN_00405050(param_1 + 0x16c0);
    return;
  case 0xd:
    FUN_00416440(param_1 + 0x184c);
    return;
  default:
    FUN_00423500();
    _strrchr(s_C__Data_source_DevStudio__vette__00454474,0x5c);
    pcVar1 = FUN_0041a7a0(param_1);
    FUN_0042ca5e(local_98,(byte *)s_Missing_case___s__in___s__row__d_0045442c,pcVar1);
    MessageBoxA((HWND)0x0,local_98,s_Error_00454424,0x10);
    return;
  }
}



