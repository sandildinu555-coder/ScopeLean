def B01 : Prop := ∀ n : Nat, ∃ m : Nat, n < m
theorem proof_B01 : B01 := fun n => ⟨n+1, Nat.lt_succ_self n⟩

def B02 : Prop := ∀ x y z : Int, x = y → y = z → x = z
theorem proof_B02 : B02 := fun _ _ _ h k => h.trans k

def B03 : Prop := ∀ n : Nat, 0 < n → n ≠ 0
theorem proof_B03 : B03 := fun _ h => Nat.ne_of_gt h

def B04 : Prop := ∀ x y : Int, 2 ∣ x → 2 ∣ y → 2 ∣ (x + y)
theorem proof_B04 : B04 := fun _ _ hx hy => Int.dvd_add hx hy

def B05 : Prop := ∀ x : Int, x + 0 = x
theorem proof_B05 : B05 := Int.add_zero

def B06 : Prop := ∀ f : Nat → Nat, id ∘ f = f
theorem proof_B06 : B06 := fun _ => rfl

def B07 : Prop := ∀ a : Nat → Nat, (∀ n : Nat, a n = 7) → a 7 = 7
theorem proof_B07 : B07 := fun _ h => h 7

def B08 : Prop := ∀ A B : Nat → Prop, ∀ n : Nat, (A n ∧ B n) → A n
theorem proof_B08 : B08 := fun _ _ _ h => h.1

def B09 : Prop := ∀ x y : Int, 0 ≤ x → 0 ≤ y → 0 ≤ x + y
theorem proof_B09 : B09 := fun _ _ hx hy => Int.add_nonneg hx hy

def B10 : Prop := ∀ n : Nat, n > n
theorem refute_B10 : ¬ B10 := fun h => Nat.lt_irrefl 0 (h 0)
