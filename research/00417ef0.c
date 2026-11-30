/* Function 00417ef0 FUN_00417ef0 */

void __fastcall FUN_00417ef0(int param_1)

{
  if (*(int *)(param_1 + 4) < 1) {
    *(undefined4 *)(param_1 + 4) = 2;
  }
  else {
    *(int *)(param_1 + 4) = *(int *)(param_1 + 4) + -1;
  }
  FUN_00417ea0(param_1);
  return;
}



