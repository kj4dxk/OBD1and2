/* Function 00417ed0 FUN_00417ed0 */

void __fastcall FUN_00417ed0(int param_1)

{
  if (*(int *)(param_1 + 4) < 2) {
    *(int *)(param_1 + 4) = *(int *)(param_1 + 4) + 1;
  }
  else {
    *(undefined4 *)(param_1 + 4) = 0;
  }
  FUN_00417ea0(param_1);
  return;
}



