import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# Set the plot style
sns.set(style="whitegrid")

# Sample size
size = 10000

# Generate samples from common distributions
uniform_data = np.random.uniform(low=0, high=10, size=size)
normal_data = np.random.normal(loc=0, scale=1, size=size)
exponential_data = np.random.exponential(scale=1, size=size)
poisson_data = np.random.poisson(lam=4, size=size)
bernoulli_data = np.random.binomial(n=1, p=0.5, size=size)
binomial_data = np.random.binomial(n=10, p=0.5, size=size)

# Plot setup
fig, axs = plt.subplots(3, 2, figsize=(14, 12))
axs = axs.flatten()

# Uniform Distribution
sns.histplot(uniform_data, bins=50, kde=False, ax=axs[0], color="skyblue")
axs[0].set_title("Uniform Distribution (0 to 10)")

# Normal Distribution
sns.histplot(normal_data, bins=50, kde=True, ax=axs[1], color="lightgreen")
axs[1].set_title("Normal Distribution (mean=0, std=1)")

# Exponential Distribution
sns.histplot(exponential_data, bins=50, kde=True, ax=axs[2], color="salmon")
axs[2].set_title("Exponential Distribution (λ=1)")

# Poisson Distribution
sns.histplot(poisson_data, bins=30, kde=False, ax=axs[3], color="plum")
axs[3].set_title("Poisson Distribution (λ=4)")

# Bernoulli Distribution
sns.histplot(bernoulli_data, bins=2, kde=False, ax=axs[4], color="orange")
axs[4].set_title("Bernoulli Distribution (p=0.5)")

# Binomial Distribution
sns.histplot(binomial_data, bins=11, kde=False, ax=axs[5], color="lightcoral")
axs[5].set_title("Binomial Distribution (n=10, p=0.5)")

# Final layout
plt.tight_layout()
plt.show()