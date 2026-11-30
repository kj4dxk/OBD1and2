/* Function 004241f0 FUN_004241f0 */

void __thiscall FUN_004241f0(void *this,uint param_1)

{
  SendMessageA(*(HWND *)((int)this + 0x564),0xf1,param_1 & 0x80,0);
  SendMessageA(*(HWND *)((int)this + 0xa8c),0xf1,param_1 & 0x40,0);
  SendMessageA(*(HWND *)((int)this + 0xa50),0xf1,param_1 & 0x20,0);
  SendMessageA(*(HWND *)((int)this + 0xa14),0xf1,param_1 & 0x10,0);
  SendMessageA(*(HWND *)((int)this + 0x9d8),0xf1,param_1 & 8,0);
  SendMessageA(*(HWND *)((int)this + 0x99c),0xf1,param_1 & 4,0);
  SendMessageA(*(HWND *)((int)this + 0x7bc),0xf1,param_1 & 2,0);
  SendMessageA(*(HWND *)((int)this + 0x780),0xf1,param_1 & 1,0);
  return;
}



