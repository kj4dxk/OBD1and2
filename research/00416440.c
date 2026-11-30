/* Function 00416440 FUN_00416440 */

/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

void __fastcall FUN_00416440(int param_1)

{
  void *this;
  float10 fVar1;
  float10 fVar2;
  float fVar3;
  int iVar4;
  undefined4 uVar5;
  float10 fVar6;
  float10 fVar7;
  int iVar8;
  float local_104 [10];
  int local_dc [17];
  float local_98 [16];
  int local_58 [22];
  
  iVar8 = 0x17;
  this = *(void **)(param_1 + 0xc);
  iVar4 = FUN_004010e0(this,0);
  iVar4 = FUN_004247a0(*(void **)(param_1 + 0x1dc),iVar4,iVar8);
  if (iVar4 == 0) {
    iVar4 = FUN_004010a0(this,0,0);
    *(int *)(param_1 + 0x10) = iVar4;
    uVar5 = FUN_004010a0(this,1,0);
    *(undefined4 *)(param_1 + 0x14) = uVar5;
    uVar5 = FUN_004010a0(this,2,0);
    *(undefined4 *)(param_1 + 0x18) = uVar5;
    uVar5 = FUN_004010a0(this,3,0);
    *(undefined4 *)(param_1 + 0x1c) = uVar5;
    uVar5 = FUN_004010a0(this,4,0);
    *(undefined4 *)(param_1 + 0x20) = uVar5;
    uVar5 = FUN_004010a0(this,5,0);
    *(undefined4 *)(param_1 + 0x24) = uVar5;
    uVar5 = FUN_004010a0(this,6,0);
    *(undefined4 *)(param_1 + 0x28) = uVar5;
    uVar5 = FUN_004010a0(this,7,0);
    *(undefined4 *)(param_1 + 0x2c) = uVar5;
    uVar5 = FUN_004010a0(this,8,0);
    *(undefined4 *)(param_1 + 0x30) = uVar5;
    uVar5 = FUN_004010a0(this,9,0);
    *(undefined4 *)(param_1 + 0x34) = uVar5;
    uVar5 = FUN_004010a0(this,10,0);
    *(undefined4 *)(param_1 + 0x38) = uVar5;
    uVar5 = FUN_004010a0(this,0xb,0);
    *(undefined4 *)(param_1 + 0x3c) = uVar5;
    uVar5 = FUN_004010a0(this,0xc,0);
    *(undefined4 *)(param_1 + 0x40) = uVar5;
    uVar5 = FUN_004010a0(this,0xd,0);
    *(undefined4 *)(param_1 + 0x44) = uVar5;
    uVar5 = FUN_004010a0(this,0xe,0);
    *(undefined4 *)(param_1 + 0x48) = uVar5;
    uVar5 = FUN_004010a0(this,0xf,0);
    *(undefined4 *)(param_1 + 0x4c) = uVar5;
    uVar5 = FUN_004010a0(this,0x10,0);
    *(undefined4 *)(param_1 + 0x50) = uVar5;
    uVar5 = FUN_004010a0(this,0x11,0);
    *(undefined4 *)(param_1 + 0x54) = uVar5;
    uVar5 = FUN_004010a0(this,0x12,0);
    *(undefined4 *)(param_1 + 0x58) = uVar5;
    uVar5 = FUN_004010a0(this,0x13,0);
    *(undefined4 *)(param_1 + 0x5c) = uVar5;
    uVar5 = FUN_004010a0(this,0x14,0);
    *(undefined4 *)(param_1 + 0x60) = uVar5;
    uVar5 = FUN_004010a0(this,0x15,0);
    *(undefined4 *)(param_1 + 100) = uVar5;
    uVar5 = FUN_004010a0(this,0x16,0);
    *(undefined4 *)(param_1 + 0x68) = uVar5;
    *(int *)(param_1 + 0x6c) = *(int *)(param_1 + 0x14) * 0x100 + *(int *)(param_1 + 0x18);
    fVar6 = FUN_00417d70(*(int *)(param_1 + 0x20));
    *(float *)(param_1 + 0x70) = (float)fVar6;
    fVar1 = (float10)_DAT_00449af0;
    fVar2 = (float10)_DAT_00449aec;
    fVar7 = (float10)_DAT_00449ae8;
    *(int *)(param_1 + 0x84) = *(int *)(param_1 + 0x2c) * 0x19;
    *(float *)(param_1 + 0x74) = (float)(fVar6 * fVar1 * fVar2 + fVar7);
    *(float *)(param_1 + 0x78) = (float)*(int *)(param_1 + 0x24) * _DAT_00449ae4;
    *(float *)(param_1 + 0x7c) = (float)*(int *)(param_1 + 0x28) * _DAT_00449ae0;
    *(float *)(param_1 + 0x80) = ((float)*(int *)(param_1 + 0x28) + _DAT_00449adc) * _DAT_00449ad8;
    fVar3 = (float)*(int *)(param_1 + 0x30) * _DAT_00449ae0;
    *(float *)(param_1 + 0x88) = fVar3;
    fVar7 = (float10)FUN_00423a50(fVar3);
    *(float *)(param_1 + 0x8c) = (float)fVar7;
    *(float *)(param_1 + 0x90) = (float)*(int *)(param_1 + 0x38) * _DAT_00449ad4;
    fVar3 = (float)*(int *)(param_1 + 0x4c) * _DAT_00449af4;
    *(uint *)(param_1 + 0xa4) = *(uint *)(param_1 + 0x48) & 0x80;
    *(float *)(param_1 + 0x94) = fVar3;
    local_104[0] = 20.0;
    local_104[1] = 30.0;
    local_104[2] = 40.0;
    local_104[3] = 50.0;
    local_104[4] = 60.0;
    local_104[5] = 70.0;
    local_104[6] = 80.0;
    *(float *)(param_1 + 0x98) = (float)*(int *)(param_1 + 0x60) * _DAT_00449af4;
    local_104[7] = 90.0;
    local_104[8] = 100.0;
    local_104[9] = -1.0;
    local_dc[0] = 400;
    local_dc[1] = 800;
    local_dc[2] = 0x4b0;
    local_dc[3] = 0x640;
    local_dc[4] = 2000;
    local_dc[5] = 0x960;
    local_dc[6] = 0xaf0;
    *(float *)(param_1 + 0x9c) = (float)*(int *)(param_1 + 100) * _DAT_00449b2c;
    local_dc[7] = 0xc80;
    local_dc[8] = 0xe10;
    local_dc[9] = 4000;
    local_dc[10] = 0x1130;
    local_dc[0xb] = 0x12c0;
    local_dc[0xc] = 0x1450;
    local_dc[0xd] = 0x15e0;
    local_dc[0xe] = 6000;
    local_dc[0xf] = 0x1900;
    local_dc[0x10] = 0xffffffff;
    *(float *)(param_1 + 0xa0) = (float)*(int *)(param_1 + 0x68) * _DAT_00449b28;
    FUN_00423960(*(float *)(param_1 + 0x80),*(int *)(param_1 + 0x84),local_104,local_dc);
    if ((*(int *)(param_1 + 0xa4) != 0) && (*(float *)(param_1 + 0x8c) < _DAT_00449af8)) {
      FUN_00423990(*(float *)(param_1 + 0x80),*(int *)(param_1 + 0x84),*(int *)(param_1 + 0x58),
                   local_104,local_dc);
      FUN_004239c0(*(float *)(param_1 + 0x80),*(int *)(param_1 + 0x84),*(int *)(param_1 + 0x34),
                   local_104,local_dc);
    }
    FUN_004239f0(*(float *)(param_1 + 0x80),*(int *)(param_1 + 0x84),*(float *)(param_1 + 0x90),
                 local_104,local_dc);
    local_98[0] = 30.0;
    local_98[1] = 35.0;
    local_98[2] = 40.0;
    local_98[3] = 45.0;
    local_98[4] = 50.0;
    local_98[5] = 55.0;
    local_98[6] = 60.0;
    local_98[7] = 65.0;
    local_98[8] = 70.0;
    local_98[9] = 75.0;
    local_98[10] = 80.0;
    local_98[0xb] = 85.0;
    local_98[0xc] = 90.0;
    local_98[0xd] = 95.0;
    local_98[0xe] = 100.0;
    local_98[0xf] = -1.0;
    local_58[0] = 400;
    local_58[1] = 600;
    local_58[2] = 800;
    local_58[3] = 1000;
    local_58[4] = 0x4b0;
    local_58[5] = 0x578;
    local_58[6] = 0x640;
    local_58[7] = 0x708;
    local_58[8] = 2000;
    local_58[9] = 0x898;
    local_58[10] = 0x960;
    local_58[0xb] = 0xaf0;
    local_58[0xc] = 0xc80;
    local_58[0xd] = 0xe10;
    local_58[0xe] = 4000;
    local_58[0xf] = 0x1130;
    local_58[0x10] = 0x12c0;
    local_58[0x11] = 0x1450;
    local_58[0x12] = 0x15e0;
    local_58[0x13] = 6000;
    local_58[0x14] = 0x1900;
    local_58[0x15] = 0xffffffff;
    FUN_00423a20(*(float *)(param_1 + 0x80),*(int *)(param_1 + 0x84),*(int *)(param_1 + 0x54),
                 local_98,local_58);
    FUN_00416080((int *)(param_1 + 0x10),(int *)(param_1 + 0xa8),(int *)(param_1 + 0x140));
  }
  return;
}



