import java.util.ArrayList;
import java.util.List;

/**
 * Ejemplo de un árbol binario de búsqueda para valores enteros.
 * Los valores menores van a la izquierda y los mayores a la derecha.
 */
public class ArbolBinarioBusqueda {
    private Nodo raiz;

    public void insertar(int valor) {
        raiz = insertarRec(raiz, valor);
    }

    private Nodo insertarRec(Nodo actual, int valor) {
        if (actual == null) {
            return new Nodo(valor);
        }

        if (valor < actual.valor) {
            actual.izquierdo = insertarRec(actual.izquierdo, valor);
        } else if (valor > actual.valor) {
            actual.derecho = insertarRec(actual.derecho, valor);
        }
        // Si el valor ya existe, no se agrega un duplicado.
        return actual;
    }

    public boolean buscar(int valor) {
        Nodo actual = raiz;
        while (actual != null) {
            if (valor == actual.valor) {
                return true;
            }
            actual = valor < actual.valor ? actual.izquierdo : actual.derecho;
        }
        return false;
    }

    public boolean eliminar(int valor) {
        if (!buscar(valor)) {
            return false;
        }
        raiz = eliminarRec(raiz, valor);
        return true;
    }

    private Nodo eliminarRec(Nodo actual, int valor) {
        if (valor < actual.valor) {
            actual.izquierdo = eliminarRec(actual.izquierdo, valor);
        } else if (valor > actual.valor) {
            actual.derecho = eliminarRec(actual.derecho, valor);
        } else {
            if (actual.izquierdo == null) {
                return actual.derecho;
            }
            if (actual.derecho == null) {
                return actual.izquierdo;
            }

            Nodo sucesor = minimo(actual.derecho);
            actual.valor = sucesor.valor;
            actual.derecho = eliminarRec(actual.derecho, sucesor.valor);
        }
        return actual;
    }

    private Nodo minimo(Nodo nodo) {
        while (nodo.izquierdo != null) {
            nodo = nodo.izquierdo;
        }
        return nodo;
    }

    public List<Integer> recorridoInorden() {
        List<Integer> resultado = new ArrayList<>();
        inorden(raiz, resultado);
        return resultado;
    }

    private void inorden(Nodo nodo, List<Integer> resultado) {
        if (nodo != null) {
            inorden(nodo.izquierdo, resultado);
            resultado.add(nodo.valor);
            inorden(nodo.derecho, resultado);
        }
    }

    public List<Integer> recorridoPreorden() {
        List<Integer> resultado = new ArrayList<>();
        preorden(raiz, resultado);
        return resultado;
    }

    private void preorden(Nodo nodo, List<Integer> resultado) {
        if (nodo != null) {
            resultado.add(nodo.valor);
            preorden(nodo.izquierdo, resultado);
            preorden(nodo.derecho, resultado);
        }
    }

    public List<Integer> recorridoPostorden() {
        List<Integer> resultado = new ArrayList<>();
        postorden(raiz, resultado);
        return resultado;
    }

    private void postorden(Nodo nodo, List<Integer> resultado) {
        if (nodo != null) {
            postorden(nodo.izquierdo, resultado);
            postorden(nodo.derecho, resultado);
            resultado.add(nodo.valor);
        }
    }

    public int altura() {
        return altura(raiz);
    }

    private int altura(Nodo nodo) {
        if (nodo == null) {
            return 0;
        }
        return 1 + Math.max(altura(nodo.izquierdo), altura(nodo.derecho));
    }

    private static class Nodo {
        private int valor;
        private Nodo izquierdo;
        private Nodo derecho;

        private Nodo(int valor) {
            this.valor = valor;
        }
    }

    public static void main(String[] args) {
        ArbolBinarioBusqueda arbol = new ArbolBinarioBusqueda();
        int[] valores = {50, 30, 70, 20, 40, 60, 80};

        for (int valor : valores) {
            arbol.insertar(valor);
        }

        System.out.println("Inorden: " + arbol.recorridoInorden());
        System.out.println("Preorden: " + arbol.recorridoPreorden());
        System.out.println("Postorden: " + arbol.recorridoPostorden());
        System.out.println("¿Está el 60? " + arbol.buscar(60));
        System.out.println("Altura: " + arbol.altura() + " niveles");
        System.out.println("Se eliminó el 30: " + arbol.eliminar(30));
        System.out.println("Inorden actualizado: " + arbol.recorridoInorden());
    }
}
