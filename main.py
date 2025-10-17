\
    # main.py
    # Simple Image Encryption Tool (Tkinter)
    # Educational pixel-manipulation operations: Add/Subtract, XOR, Shuffle (seed), Swap pairs.
    # Requirements: Pillow, numpy
    #
    # Run: python main.py
    #
    # This tool operates on copies of images you open and can save the modified image.
    # Decryption (inverse) is available for the provided operations (when using the same parameters/seed).

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import os, random

SUPPORTED = [("Image files", ("*.png", "*.jpg", "*.jpeg", "*.bmp", "*.gif")), ("All files", "*.*")]

def add_value(img, value):
        # add value modulo 256 to each channel
        import numpy as np
        arr = np.array(img, dtype='int32')  # avoid overflow
        arr = (arr + int(value)) % 256
        return Image.fromarray(arr.astype('uint8'), mode=img.mode)

def xor_value(img, value):
        import numpy as np
        arr = np.array(img, dtype='uint8')
        arr = arr ^ int(value)
        return Image.fromarray(arr, mode=img.mode)

def swap_pairs(img, swaps, seed):
        # deterministic swaps of pixel positions based on seed
        import numpy as np
        w, h = img.size
        arr = np.array(img)
        rng = random.Random(int(seed))
        total = w * h
        for _ in range(int(swaps)):
            i = rng.randrange(total)
            j = rng.randrange(total)
            yi, xi = divmod(i, w)
            yj, xj = divmod(j, w)
            tmp = arr[yi, xi].copy()
            arr[yi, xi] = arr[yj, xj]
            arr[yj, xj] = tmp
        return Image.fromarray(arr, mode=img.mode)

def shuffle_pixels_with_indices(img, seed):
        # deterministic shuffle using permutation; reversible by applying inverse permutation
        import numpy as np
        w, h = img.size
        arr = np.array(img)
        flat = arr.reshape((-1, arr.shape[2])) if arr.ndim==3 else arr.reshape((-1,1))
        rng = random.Random(int(seed))
        indices = list(range(flat.shape[0]))
        rng.shuffle(indices)
        shuffled = flat[indices]
        out = shuffled.reshape(arr.shape)
        return Image.fromarray(out.astype('uint8'), mode=img.mode), indices

def unshuffle_pixels_with_indices(img, indices):
        import numpy as np
        arr = np.array(img)
        flat = arr.reshape((-1, arr.shape[2])) if arr.ndim==3 else arr.reshape((-1,1))
        inv = [0]*len(indices)
        for i, idx in enumerate(indices):
            inv[idx] = i
        restored = flat[inv]
        out = restored.reshape(arr.shape)
        return Image.fromarray(out.astype('uint8'), mode=img.mode)

class App:
        def __init__(self, root):
            self.root = root
            root.title("Image Encryption Tool - Pixel Manipulation (Safe Demo)")
            root.geometry("1000x700")

            control = tk.Frame(root)
            control.pack(side=tk.LEFT, fill=tk.Y, padx=6, pady=6)

            tk.Button(control, text="Open Image", command=self.open_image).pack(fill=tk.X, pady=4)
            tk.Button(control, text="Save Image As...", command=self.save_image).pack(fill=tk.X, pady=4)
            tk.Button(control, text="Reset (reload original)", command=self.reset_image).pack(fill=tk.X, pady=4)

            # Operation options
            ttk.Label(control, text="Operation:").pack(pady=(12,0))
            self.op_var = tk.StringVar(value="add")
            ops = [("Add/Subtract value", "add"), ("XOR value", "xor"), ("Swap pairs", "swap"), ("Shuffle pixels", "shuffle")]
            for text, val in ops:
                ttk.Radiobutton(control, text=text, variable=self.op_var, value=val).pack(anchor="w")

            # Parameters frame
            params = tk.LabelFrame(control, text="Parameters")
            params.pack(fill=tk.X, pady=8)
            ttk.Label(params, text="Value (0-255)").pack(anchor="w")
            self.value_entry = ttk.Entry(params)
            self.value_entry.insert(0, "10")
            self.value_entry.pack(fill=tk.X, pady=2)

            ttk.Label(params, text="Swaps (for Swap pairs)").pack(anchor="w")
            self.swaps_entry = ttk.Entry(params)
            self.swaps_entry.insert(0, "1000")
            self.swaps_entry.pack(fill=tk.X, pady=2)

            ttk.Label(params, text="Seed (int, for deterministic behavior)").pack(anchor="w")
            self.seed_entry = ttk.Entry(params)
            self.seed_entry.insert(0, "42")
            self.seed_entry.pack(fill=tk.X, pady=2)

            ttk.Button(control, text="Apply (Encrypt)", command=self.apply_op).pack(fill=tk.X, pady=(10,4))
            ttk.Button(control, text="Apply Inverse (Decrypt)", command=self.apply_inverse).pack(fill=tk.X, pady=4)

            ttk.Label(
    control,
    text=(
        "Notes:\n"
        "- Use the same parameters/seed to reverse operations.\n"
        "- 'Shuffle' stores the permutation in memory (saved only for current session)."
    )
).pack(pady=(8, 0))


            # Canvas / preview
            preview = tk.Frame(root)
            preview.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=6, pady=6)
            self.canvas = tk.Label(preview)
            self.canvas.pack(fill=tk.BOTH, expand=True)

            # Internal state
            self.image = None
            self.original = None
            self.tkimage = None
            self.last_perm = None  # store indices for shuffle inverse

        def open_image(self):
            path = filedialog.askopenfilename(filetypes=SUPPORTED)
            if not path:
                return
            img = Image.open(path).convert('RGBA')
            self.image = img.copy()
            self.original = img.copy()
            self.last_perm = None
            self.show_image()

        def save_image(self):
            if not self.image:
                messagebox.showinfo("No image", "Open an image first.")
                return
            path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=SUPPORTED)
            if not path:
                return
            self.image.save(path)
            messagebox.showinfo("Saved", f"Saved to {path}")

        def reset_image(self):
            if self.original:
                self.image = self.original.copy()
                self.last_perm = None
                self.show_image()

        def show_image(self):
            if not self.image:
                return
            img = self.image.copy()
            # resize to fit preview area while keeping aspect
            w, h = img.size
            max_w, max_h = 850, 650
            scale = min(max_w/w, max_h/h, 1)
            new_size = (int(w*scale), int(h*scale))
            img = img.resize(new_size, Image.ANTIALIAS)
            self.tkimage = ImageTk.PhotoImage(img)
            self.canvas.config(image=self.tkimage)

        def apply_op(self):
            if not self.image:
                messagebox.showinfo("No image", "Open an image first.")
                return
            op = self.op_var.get()
            try:
                if op == 'add':
                    val = int(self.value_entry.get())
                    self.image = add_value(self.image, val)
                elif op == 'xor':
                    val = int(self.value_entry.get())
                    self.image = xor_value(self.image, val)
                elif op == 'swap':
                    swaps = int(self.swaps_entry.get())
                    seed = int(self.seed_entry.get())
                    self.image = swap_pairs(self.image, swaps, seed)
                elif op == 'shuffle':
                    seed = int(self.seed_entry.get())
                    self.image, indices = shuffle_pixels_with_indices(self.image, seed)
                    self.last_perm = indices
                else:
                    messagebox.showerror("Unknown op", "Unknown operation selected.")
                    return
                self.show_image()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        def apply_inverse(self):
            if not self.image:
                messagebox.showinfo("No image", "Open an image first.")
                return
            op = self.op_var.get()
            try:
                if op == 'add':
                    val = int(self.value_entry.get())
                    self.image = add_value(self.image, -val)
                elif op == 'xor':
                    val = int(self.value_entry.get())
                    self.image = xor_value(self.image, val)  # XOR is its own inverse
                elif op == 'swap':
                    swaps = int(self.swaps_entry.get())
                    seed = int(self.seed_entry.get())
                    # Re-applying the same deterministic swaps will reverse the effect
                    self.image = swap_pairs(self.image, swaps, seed)
                elif op == 'shuffle':
                    if self.last_perm is None:
                        seed = int(self.seed_entry.get())
                        # regenerate indices deterministically to invert
                        _, indices = shuffle_pixels_with_indices(self.image, seed)
                        self.image = unshuffle_pixels_with_indices(self.image, indices)
                    else:
                        self.image = unshuffle_pixels_with_indices(self.image, self.last_perm)
                        self.last_perm = None
                else:
                    messagebox.showerror("Unknown op", "Unknown operation selected.")
                    return
                self.show_image()
            except Exception as e:
                messagebox.showerror("Error", str(e))

if __name__ == '__main__':
        root = tk.Tk()
        app = App(root)
        root.mainloop()
