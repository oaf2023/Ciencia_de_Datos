# Import necessary libraries
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import plotly.express  as px
import plotly.graph_objects as po

# Load the dataset
df = pd.read_csv('CC GENERAL.csv', sep=',')

# Describe the dataset
print(df.describe())

# Shape of the dataset
print(df.shape)

# Check for missing values
print(df.isna().sum())

# Fill missing values
df.fillna(0, inplace=True)
print(df.isna().sum())

# Prepare the data for clustering
credit_card = df.iloc[:, 1:].values

# Normalize the data
normalizarDados = StandardScaler()
credit_card = normalizarDados.fit_transform(credit_card)
print(credit_card)

# Determine the optimal number of clusters using the Elbow Method
wcssCC = []
for i in range(1, 11):
    kmeansCC = KMeans(n_clusters=i, init='k-means++', max_iter=300, n_init=10, random_state=0)
    kmeansCC.fit(credit_card)
    wcssCC.append(kmeansCC.inertia_)

# Print WCSS values
for i in range(len(wcssCC)):
    print(f'Cluster {i + 1}: {wcssCC[i]}')

graficoCotovelo = px.line(x=range(1,11),y=wcssCC)
graficoCotovelo.update_xaxes(title_text="Numero de Clusters")
graficoCotovelo.update_yaxes(title_text="Valor de WCSS")
graficoCotovelo.update_layout(title_text="Gráfico de Cotovelo ", title_x = 0.5)
graficoCotovelo.show()

# Apply KMeans clustering
kmeansCCFinal = KMeans(n_clusters=4, random_state=0)
y_kmeansCC = kmeansCCFinal.fit_predict(credit_card)
print(y_kmeansCC)

# Print centroids
centroides = kmeansCCFinal.cluster_centers_
print(centroides)

# Plot the clusters
df['Cluster'] = y_kmeansCC

# Reduce dimensions to 2D for visualization using PCA
from sklearn.decomposition import PCA
pca = PCA(n_components=2)
credit_card_2d = pca.fit_transform(credit_card)

df['PCA1'] = credit_card_2d[:, 0]
df['PCA2'] = credit_card_2d[:, 1]

# Create a scatter plot for the clusters
fig = px.scatter(df, x='PCA1', y='PCA2', color='Cluster', title='Clusters Visualization')
fig.show()


# Save the dataframe with cluster information to a new Excel file
output_path = 'CC_GENERAL_with_clusters.xlsx'
df.to_excel(output_path, index=False)

print(f"El archivo con los clusters se ha guardado en: {output_path}")